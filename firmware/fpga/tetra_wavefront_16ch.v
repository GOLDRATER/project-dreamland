// Project Dreamland v18.3.0 (PLAN-91) — 160 MHz (6.25 ns) 16-Channel Synchronous Ultrasonic
// Wavefront Delay-and-Sum Beamforming & Vortex Doppler Phase-Difference RTL Core.
// Spatial quantum: 6.25 ns * 343.2 m/s = 2.145 um (52.08x finer than RP2350 PIO 3.072 MHz).
// Uses pure Verilog-2005 flattened buses and odd-symmetric signed [63:0] Q16.16 RNE arithmetic.

`timescale 1ns/1ps

module tetra_wavefront_16ch #(
    parameter [23:0] TIMEOUT_TICKS = 24'd16000000
) (
    input  wire         clk_160m,
    input  wire         rst_n,
    input  wire         host_heartbeat_async,
    input  wire         ext_trig_async,
    input  wire         arm_enable,
    input  wire [511:0] ch_samples_q16,
    input  wire [511:0] ch_weights_q16,
    output reg  [63:0]  wavefront_sum_q16,
    output reg  [63:0]  vortex_doppler_q16,
    output wire         tx_enable_out,
    output wire         deadman_tripped,
    output wire [23:0]  deadman_cnt,
    output wire         trig_sync_out
);
    wire tx_enable_int;

    deadman_cdc_interlock #(
        .TIMEOUT_TICKS(TIMEOUT_TICKS)
    ) u_interlock (
        .clk_160m             (clk_160m),
        .rst_n                (rst_n),
        .host_heartbeat_async (host_heartbeat_async),
        .ext_trig_async       (ext_trig_async),
        .arm_enable           (arm_enable),
        .trig_sync_out        (trig_sync_out),
        .deadman_cnt          (deadman_cnt),
        .deadman_tripped      (deadman_tripped),
        .tx_enable            (tx_enable_int)
    );

    assign tx_enable_out = tx_enable_int & (~deadman_tripped);

    // Odd-symmetric signed 64-bit Q16.16 Round-to-Nearest-Even multiply
    function signed [63:0] q16_mul_rne;
        input signed [31:0] a;
        input signed [31:0] b;
        reg signed [63:0] a64;
        reg signed [63:0] b64;
        reg signed [63:0] prod;
        reg signed [63:0] abs_p;
        reg signed [63:0] quot;
        reg [15:0]        frac;
        reg               neg;
        reg               round_up;
        reg signed [63:0] abs_r;
        begin
            a64      = {{32{a[31]}}, a};
            b64      = {{32{b[31]}}, b};
            prod     = a64 * b64;
            neg      = prod[63];
            abs_p    = neg ? -prod : prod;
            frac     = abs_p[15:0];
            quot     = abs_p >> 16;
            round_up = (frac > 16'h8000) || ((frac == 16'h8000) && quot[0]);
            abs_r    = quot + (round_up ? 64'sd1 : 64'sd0);
            q16_mul_rne = neg ? -abs_r : abs_r;
        end
    endfunction

    reg signed [63:0] acc_beam;
    reg signed [63:0] acc_vortex;
    reg signed [31:0] s_i;
    reg signed [31:0] w_i;
    reg signed [63:0] term_i;
    integer idx;

    always @(*) begin
        acc_beam   = 64'sd0;
        acc_vortex = 64'sd0;
        s_i        = 32'sd0;
        w_i        = 32'sd0;
        term_i     = 64'sd0;
        for (idx = 0; idx < 16; idx = idx + 1) begin
            s_i    = $signed(ch_samples_q16[idx*32 +: 32]);
            w_i    = $signed(ch_weights_q16[idx*32 +: 32]);
            term_i = q16_mul_rne(s_i, w_i);
            acc_beam = acc_beam + term_i;
            if ((idx & 1) == 0) begin
                acc_vortex = acc_vortex + term_i;
            end else begin
                acc_vortex = acc_vortex - term_i;
            end
        end
    end

    always @(posedge clk_160m) begin
        if (!rst_n || !tx_enable_out) begin
            wavefront_sum_q16  <= 64'd0;
            vortex_doppler_q16 <= 64'd0;
        end else begin
            wavefront_sum_q16  <= acc_beam;
            vortex_doppler_q16 <= acc_vortex;
        end
    end

`ifdef FORMAL
    always @(posedge clk_160m) begin
        if (deadman_tripped) begin
            assert(tx_enable_out == 1'b0);
        end
        if (deadman_cnt == TIMEOUT_TICKS) begin
            assert(tx_enable_out == 1'b0);
        end
    end
`endif

endmodule
