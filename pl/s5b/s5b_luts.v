// zynq-selfmap probe design s5b — the 64 LUTs and their nets. docs/s5_plan.md, section 21. Written by make_s5b.py.
//
// Each input of each LUT hangs on a bit of the address or on the output of another of the LUTs, as pl/s5b/nets.json
// has it. What a LUT holds here is the word the design is routed with; the build script then gives the LUTs the
// contents of each member.

`default_nettype none

module s5b_luts (
    input  wire [5:0]  a,
    output wire [63:0] o
);
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h5C60208FA856FF41)) lut0 (.O(o[0]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hC6F00AE2A836A285)) lut1 (.O(o[1]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h2018B9504B807217)) lut2 (.O(o[2]), .I0(o[3]), .I1(a[1]), .I2(o[13]), .I3(o[11]), .I4(a[4]), .I5(o[54]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hFA67E89D09DC1AB3)) lut3 (.O(o[3]), .I0(o[11]), .I1(a[1]), .I2(a[2]), .I3(o[35]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h4BFCA46AE22D565B)) lut4 (.O(o[4]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h8D43377911B1E8A9)) lut5 (.O(o[5]), .I0(o[59]), .I1(o[31]), .I2(a[2]), .I3(o[39]), .I4(o[38]), .I5(o[50]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h317E73EF43641C0C)) lut6 (.O(o[6]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h6B2E04A88DED161A)) lut7 (.O(o[7]), .I0(a[0]), .I1(a[1]), .I2(o[25]), .I3(a[3]), .I4(o[40]), .I5(o[56]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hC722191AC0A53357)) lut8 (.O(o[8]), .I0(o[11]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(o[35]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h95FB67A44D9DB590)) lut9 (.O(o[9]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hB57B39F49BA2711B)) lut10 (.O(o[10]), .I0(a[3]), .I1(a[4]), .I2(a[5]), .I3(a[0]), .I4(a[1]), .I5(a[2]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hADF6802724458511)) lut11 (.O(o[11]), .I0(o[35]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(o[10]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h703F05BED97E47D7)) lut12 (.O(o[12]), .I0(a[0]), .I1(o[3]), .I2(a[2]), .I3(a[3]), .I4(o[11]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h96247E1C1A4D0954)) lut13 (.O(o[13]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(o[37]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hCCC7AD4DE30CBB26)) lut14 (.O(o[14]), .I0(a[4]), .I1(a[5]), .I2(a[0]), .I3(o[11]), .I4(a[2]), .I5(a[3]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h62BE63387E474102)) lut15 (.O(o[15]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hBE27FCB39EB782B6)) lut16 (.O(o[16]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hC74FAF4F3E0F1503)) lut17 (.O(o[17]), .I0(o[11]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hF91542867B81B931)) lut18 (.O(o[18]), .I0(a[0]), .I1(a[1]), .I2(o[35]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h8E03383616B8C7C8)) lut19 (.O(o[19]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h53D338CCE2F580CD)) lut20 (.O(o[20]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(o[46]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h93BA4B7485654A34)) lut21 (.O(o[21]), .I0(a[2]), .I1(o[11]), .I2(a[4]), .I3(o[8]), .I4(o[30]), .I5(o[53]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h762961DC0063D22F)) lut22 (.O(o[22]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h0B2A4C6B2E4E1709)) lut23 (.O(o[23]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(o[11]), .I4(o[24]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h120ADEE8418A47D5)) lut24 (.O(o[24]), .I0(a[0]), .I1(a[1]), .I2(o[35]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hFBF3A04820B04E4C)) lut25 (.O(o[25]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hB43BB7B9909B80E6)) lut26 (.O(o[26]), .I0(a[2]), .I1(a[3]), .I2(a[4]), .I3(o[51]), .I4(a[0]), .I5(a[1]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hAC164A34A8039CF2)) lut27 (.O(o[27]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h524B47CD55C8BAB4)) lut28 (.O(o[28]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hAD4C2BDBECE788A3)) lut29 (.O(o[29]), .I0(o[11]), .I1(a[1]), .I2(o[3]), .I3(a[3]), .I4(a[4]), .I5(o[52]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hCF05C519466EFEE2)) lut30 (.O(o[30]), .I0(o[11]), .I1(a[1]), .I2(a[2]), .I3(o[24]), .I4(o[23]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h4E43B41D07D45437)) lut31 (.O(o[31]), .I0(a[0]), .I1(a[1]), .I2(o[28]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h2D47CB511208CAA4)) lut32 (.O(o[32]), .I0(o[46]), .I1(a[1]), .I2(a[2]), .I3(o[63]), .I4(a[4]), .I5(o[63]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h39331A944F6083C8)) lut33 (.O(o[33]), .I0(a[5]), .I1(o[37]), .I2(a[1]), .I3(a[2]), .I4(a[3]), .I5(a[4]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h53BF42F595D46F12)) lut34 (.O(o[34]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h57A0F227ED6049A9)) lut35 (.O(o[35]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h114F8350F072DD41)) lut36 (.O(o[36]), .I0(a[0]), .I1(o[52]), .I2(a[2]), .I3(o[46]), .I4(a[4]), .I5(o[3]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h9AA30A5F19DD116F)) lut37 (.O(o[37]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(o[34]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hA109248E9DE1058D)) lut38 (.O(o[38]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(o[52]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hC17D782C81B930FE)) lut39 (.O(o[39]), .I0(o[11]), .I1(a[1]), .I2(a[2]), .I3(o[22]), .I4(o[3]), .I5(o[35]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h71CE64766B26601B)) lut40 (.O(o[40]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h143FFC90C7E59F84)) lut41 (.O(o[41]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h4FCD72F0820C1F3F)) lut42 (.O(o[42]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h1B6F1A1088BAE146)) lut43 (.O(o[43]), .I0(a[2]), .I1(o[27]), .I2(o[35]), .I3(o[26]), .I4(a[0]), .I5(o[11]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h475508A62FEE63AF)) lut44 (.O(o[44]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(o[15]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h04D04E08D3A9F860)) lut45 (.O(o[45]), .I0(a[0]), .I1(a[1]), .I2(o[21]), .I3(a[3]), .I4(a[4]), .I5(o[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hB3CEC722AF3A5B69)) lut46 (.O(o[46]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h37666FCCAD28B19F)) lut47 (.O(o[47]), .I0(o[13]), .I1(o[3]), .I2(o[20]), .I3(o[1]), .I4(o[2]), .I5(o[11]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h72A72C2E6F627502)) lut48 (.O(o[48]), .I0(a[1]), .I1(o[52]), .I2(a[3]), .I3(a[4]), .I4(o[42]), .I5(o[49]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h0424AF935CA6F636)) lut49 (.O(o[49]), .I0(a[0]), .I1(o[35]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(o[38]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h6F30D163497EB27D)) lut50 (.O(o[50]), .I0(o[6]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(o[8]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h31934DCB059FB15C)) lut51 (.O(o[51]), .I0(o[38]), .I1(o[33]), .I2(a[2]), .I3(a[3]), .I4(o[33]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h593B940C760F51A4)) lut52 (.O(o[52]), .I0(a[4]), .I1(a[5]), .I2(a[0]), .I3(a[1]), .I4(a[2]), .I5(a[3]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hA3D247DAE37B4B03)) lut53 (.O(o[53]), .I0(o[11]), .I1(a[1]), .I2(o[3]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h37D9B305F20AF15F)) lut54 (.O(o[54]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(o[7]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h8F9BAEFE1E1413C5)) lut55 (.O(o[55]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h4280E5C0E5EA0FE4)) lut56 (.O(o[56]), .I0(o[16]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h8CF409D58507D248)) lut57 (.O(o[57]), .I0(a[0]), .I1(o[60]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h5D3B32A8C80F902E)) lut58 (.O(o[58]), .I0(o[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(o[62]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h713909967519FA89)) lut59 (.O(o[59]), .I0(a[0]), .I1(o[3]), .I2(o[38]), .I3(a[3]), .I4(o[11]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hC77E9BA87B079548)) lut60 (.O(o[60]), .I0(a[0]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'hC272A6B4710DE665)) lut61 (.O(o[61]), .I0(o[44]), .I1(a[1]), .I2(a[2]), .I3(o[15]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h4CE91D9D4C4E7E3F)) lut62 (.O(o[62]), .I0(o[46]), .I1(a[1]), .I2(a[2]), .I3(a[3]), .I4(a[4]), .I5(a[5]));
    (* DONT_TOUCH = "yes" *) LUT6 #(.INIT(64'h01E88094C1BC1357)) lut63 (.O(o[63]), .I0(o[18]), .I1(o[11]), .I2(a[2]), .I3(o[18]), .I4(a[4]), .I5(a[5]));
endmodule

`default_nettype wire
