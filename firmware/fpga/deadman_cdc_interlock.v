// Project Dreamland v18.3.0 (PLAN-91) — 160 MHz Synchronous Deadman & 2-FF CDC Interlock
// Pure Verilog-2005 (compatible with yowasp-yosys read_verilog -formal and synth_ice40).
// Enforces:
//   - 2-FF clock-domain-crossing (CDC) synchronizers on host_heartbeat_async & ext_trig_async
//   - Fail-safe active-low reset (tx_enable == 0, deadman_tripped == 1)
//   - Saturating 24-bit counter capped at TIMEOUT_TICKS (default 16,000,000 = 100.0 ms @ 160 MHz)
//   - Zero wraparound past TIMEOUT_TICKS; tx_enable forced identically 0 on timeout.

`timescale 1ns/1ps

module deadman_cdc_interlock #(
    parameter [23:0] TIMEOUT_TICKS = 24'd16000000
) (
    input  wire        clk_160m,
    input  wire        rst_n,
    input  wire        host_heartbeat_async,
    input  wire        ext_trig_async,
    input  wire        arm_enable,
    output reg         trig_sync_out,
    output reg  [23:0] deadman_cnt,
    output reg         deadman_tripped,
    output reg         tx_enable
);
    // 2-FF CDC synchronizers (zero direct single-FF reads of async pins)
    reg hb_sync_ff1;
    reg hb_sync_ff2;
    reg hb_prev;
    reg trig_sync_ff1;
    reg trig_sync_ff2;

    wire hb_edge;
    assign hb_edge = hb_sync_ff2 ^ hb_prev;

    always @(posedge clk_160m) begin
        if (!rst_n) begin
            hb_sync_ff1     <= 1'b0;
            hb_sync_ff2     <= 1'b0;
            hb_prev         <= 1'b0;
            trig_sync_ff1   <= 1'b0;
            trig_sync_ff2   <= 1'b0;
            trig_sync_out   <= 1'b0;
            deadman_cnt     <= 24'd0;
            deadman_tripped <= 1'b1;
            tx_enable       <= 1'b0;
        end else begin
            // Stage 1 & Stage 2 synchronizer chain
            hb_sync_ff1   <= host_heartbeat_async;
            hb_sync_ff2   <= hb_sync_ff1;
            hb_prev       <= hb_sync_ff2;

            trig_sync_ff1 <= ext_trig_async;
            trig_sync_ff2 <= trig_sync_ff1;
            trig_sync_out <= trig_sync_ff2;

            if (hb_edge) begin
                deadman_cnt     <= 24'd0;
                deadman_tripped <= 1'b0;
                tx_enable       <= arm_enable;
            end else if (deadman_cnt >= TIMEOUT_TICKS) begin
                // Saturate strictly at TIMEOUT_TICKS (never wrap modulo 2^24)
                deadman_cnt     <= TIMEOUT_TICKS;
                deadman_tripped <= 1'b1;
                tx_enable       <= 1'b0;
            end else begin
                deadman_cnt <= deadman_cnt + 24'd1;
                if ((deadman_cnt + 24'd1) >= TIMEOUT_TICKS) begin
                    deadman_tripped <= 1'b1;
                    tx_enable       <= 1'b0;
                end else if (!arm_enable) begin
                    tx_enable <= 1'b0;
                end
            end
        end
    end

`ifdef FORMAL
    reg f_past_valid;
    initial f_past_valid = 1'b0;
    always @(posedge clk_160m) begin
        f_past_valid <= 1'b1;
        if (f_past_valid) begin
            // Inductive invariants
            assert(deadman_cnt <= TIMEOUT_TICKS);
            if (deadman_cnt == TIMEOUT_TICKS) begin
                assert(deadman_tripped == 1'b1);
                assert(tx_enable == 1'b0);
            end
            if (!$past(rst_n)) begin
                assert(tx_enable == 1'b0);
                assert(deadman_tripped == 1'b1);
                assert(deadman_cnt == 24'd0);
            end
        end
    end
`endif

endmodule
