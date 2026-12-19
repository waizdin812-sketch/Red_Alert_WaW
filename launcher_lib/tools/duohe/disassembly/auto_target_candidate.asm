# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
006F7CA0  e944e45900               jmp      0xc960e9
006F7CA5  56                       push     esi
006F7CA6  57                       push     edi
006F7CA7  8bf9                     mov      edi, ecx
006F7CA9  8b07                     mov      eax, dword ptr [edi]
006F7CAB  ff9030030000             call     dword ptr [eax + 0x330]
006F7CB1  8b74244c                 mov      esi, dword ptr [esp + 0x4c]
006F7CB5  8b17                     mov      edx, dword ptr [edi]
006F7CB7  56                       push     esi
006F7CB8  8bcf                     mov      ecx, edi
006F7CBA  88442417                 mov      byte ptr [esp + 0x17], al
006F7CBE  ff92e4020000             call     dword ptr [edx + 0x2e4]
006F7CC4  8bd8                     mov      ebx, eax
006F7CC6  8b07                     mov      eax, dword ptr [edi]
006F7CC8  53                       push     ebx
006F7CC9  8bcf                     mov      ecx, edi
006F7CCB  895c2418                 mov      dword ptr [esp + 0x18], ebx
006F7CCF  ff90f8030000             call     dword ptr [eax + 0x3f8]
006F7CD5  8b28                     mov      ebp, dword ptr [eax]
006F7CD7  8b442440                 mov      eax, dword ptr [esp + 0x40]
006F7CDB  a900820100               test     eax, 0x18200
006F7CE0  7515                     jne      0x6f7cf7
006F7CE2  8b17                     mov      edx, dword ptr [edi]
006F7CE4  53                       push     ebx
006F7CE5  56                       push     esi
006F7CE6  8bcf                     mov      ecx, edi
006F7CE8  ff92bc030000             call     dword ptr [edx + 0x3bc]
006F7CEE  83f805                   cmp      eax, 5
006F7CF1  0f84580c0000             je       0x6f894f
006F7CF7  8b4670                   mov      eax, dword ptr [esi + 0x70]
006F7CFA  bb02000000               mov      ebx, 2
006F7CFF  85c0                     test     eax, eax
006F7D01  7f16                     jg       0x6f7d19
006F7D03  8b07                     mov      eax, dword ptr [edi]
006F7D05  8bcf                     mov      ecx, edi
006F7D07  ff9084000000             call     dword ptr [eax + 0x84]
006F7D0D  399894030000             cmp      dword ptr [eax + 0x394], ebx
006F7D13  0f84360c0000             je       0x6f894f
006F7D19  85ed                     test     ebp, ebp
006F7D1B  7438                     je       0x6f7d55
006F7D1D  8b85ac000000             mov      eax, dword ptr [ebp + 0xac]
006F7D23  85c0                     test     eax, eax
006F7D25  742e                     je       0x6f7d55
006F7D27  8b16                     mov      edx, dword ptr [esi]
006F7D29  8bce                     mov      ecx, esi
006F7D2B  ff9284000000             call     dword ptr [edx + 0x84]
006F7D31  8b809c000000             mov      eax, dword ptr [eax + 0x9c]
006F7D37  8b8dac000000             mov      ecx, dword ptr [ebp + 0xac]
006F7D3D  e9d61e5300               jmp      0xc29c18
006F7D42  90                       nop      
006F7D43  90                       nop      
006F7D44  d81d384e7f00             fcomp    dword ptr [0x7f4e38]
006F7D4A  dfe0                     fnstsw   ax
006F7D4C  f6c441                   test     ah, 0x41
006F7D4F  0f85fa0b0000             jne      0x6f894f
006F7D55  8b17                     mov      edx, dword ptr [edi]
006F7D57  8bcf                     mov      ecx, edi
006F7D59  ff9284000000             call     dword ptr [edx + 0x84]
006F7D5F  399804060000             cmp      dword ptr [eax + 0x604], ebx
006F7D65  7521                     jne      0x6f7d88
006F7D67  8b06                     mov      eax, dword ptr [esi]
006F7D69  8bce                     mov      ecx, esi
006F7D6B  ff5050                   call     dword ptr [eax + 0x50]
006F7D6E  84c0                     test     al, al
006F7D70  7416                     je       0x6f7d88
006F7D72  8b16                     mov      edx, dword ptr [esi]
006F7D74  8bce                     mov      ecx, esi
006F7D76  ff92bc010000             call     dword ptr [edx + 0x1bc]
006F7D7C  3998ec000000             cmp      dword ptr [eax + 0xec], ebx
006F7D82  0f85c70b0000             jne      0x6f894f
006F7D88  85f6                     test     esi, esi
006F7D8A  0f84bf0b0000             je       0x6f894f
006F7D90  8a8681000000             mov      al, byte ptr [esi + 0x81]
006F7D96  84c0                     test     al, al
006F7D98  0f85b10b0000             jne      0x6f894f
006F7D9E  8b466c                   mov      eax, dword ptr [esi + 0x6c]
006F7DA1  85c0                     test     eax, eax
006F7DA3  0f84a60b0000             je       0x6f894f
006F7DA9  399e20020000             cmp      dword ptr [esi + 0x220], ebx
006F7DAF  7540                     jne      0x6f7df1
006F7DB1  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F7DB7  8b16                     mov      edx, dword ptr [esi]
006F7DB9  8b4830                   mov      ecx, dword ptr [eax + 0x30]
006F7DBC  8d442424                 lea      eax, [esp + 0x24]
006F7DC0  51                       push     ecx
006F7DC1  50                       push     eax
006F7DC2  8bce                     mov      ecx, esi
006F7DC4  ff5248                   call     dword ptr [edx + 0x48]
006F7DC7  50                       push     eax
006F7DC8  b9e8f78700               mov      ecx, 0x87f7e8
006F7DCD  e85ed9e6ff               call     0x565730
006F7DD2  8bc8                     mov      ecx, eax
006F7DD4  e8f7f2d8ff               call     0x4870d0
006F7DD9  84c0                     test     al, al
006F7DDB  7514                     jne      0x6f7df1
006F7DDD  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F7DE3  8b861c020000             mov      eax, dword ptr [esi + 0x21c]
006F7DE9  3bc8                     cmp      ecx, eax
006F7DEB  0f855e0b0000             jne      0x6f894f
006F7DF1  8a86d5030000             mov      al, byte ptr [esi + 0x3d5]
006F7DF7  84c0                     test     al, al
006F7DF9  0f84500b0000             je       0x6f894f
006F7DFF  8bce                     mov      ecx, esi
006F7E01  e8fabbebff               call     0x5b3a00
006F7E06  8a4804                   mov      cl, byte ptr [eax + 4]
006F7E09  84c9                     test     cl, cl
006F7E0B  0f853e0b0000             jne      0x6f894f
006F7E11  8b16                     mov      edx, dword ptr [esi]
006F7E13  8bce                     mov      ecx, esi
006F7E15  ff92c8010000             call     dword ptr [edx + 0x1c8]
006F7E1B  83f8ec                   cmp      eax, -0x14
006F7E1E  0f8c2b0b0000             jl       0x6f894f
006F7E24  8b06                     mov      eax, dword ptr [esi]
006F7E26  8d4c2424                 lea      ecx, [esp + 0x24]
006F7E2A  51                       push     ecx
006F7E2B  8bce                     mov      ecx, esi
006F7E2D  ff5048                   call     dword ptr [eax + 0x48]
006F7E30  8bd0                     mov      edx, eax
006F7E32  8b6c2454                 mov      ebp, dword ptr [esp + 0x54]
006F7E36  83fdff                   cmp      ebp, -1
006F7E39  8b02                     mov      eax, dword ptr [edx]
006F7E3B  8b4a04                   mov      ecx, dword ptr [edx + 4]
006F7E3E  8b5208                   mov      edx, dword ptr [edx + 8]
006F7E41  8954242c                 mov      dword ptr [esp + 0x2c], edx
006F7E45  745b                     je       0x6f7ea2
006F7E47  99                       cdq      
006F7E48  81e2ff000000             and      edx, 0xff
006F7E4E  03c2                     add      eax, edx
006F7E50  c1f808                   sar      eax, 8
006F7E53  668944244c               mov      word ptr [esp + 0x4c], ax
006F7E58  8bc1                     mov      eax, ecx
006F7E5A  99                       cdq      
006F7E5B  8a8e8c000000             mov      cl, byte ptr [esi + 0x8c]
006F7E61  81e2ff000000             and      edx, 0xff
006F7E67  03c2                     add      eax, edx
006F7E69  8b17                     mov      edx, dword ptr [edi]
006F7E6B  c1f808                   sar      eax, 8
006F7E6E  668944244e               mov      word ptr [esp + 0x4e], ax
006F7E73  8b44244c                 mov      eax, dword ptr [esp + 0x4c]
006F7E77  51                       push     ecx
006F7E78  8bcf                     mov      ecx, edi
006F7E7A  89442450                 mov      dword ptr [esp + 0x50], eax
006F7E7E  ff9284000000             call     dword ptr [edx + 0x84]
006F7E84  8b80b4050000             mov      eax, dword ptr [eax + 0x5b4]
006F7E8A  8d4c2450                 lea      ecx, [esp + 0x50]
006F7E8E  50                       push     eax
006F7E8F  51                       push     ecx
006F7E90  b9e8f78700               mov      ecx, 0x87f7e8
006F7E95  e89653e7ff               call     0x56d230
006F7E9A  3bc5                     cmp      eax, ebp
006F7E9C  0f85ad0a0000             jne      0x6f894f
006F7EA2  8b8f1c010000             mov      ecx, dword ptr [edi + 0x11c]
006F7EA8  32db                     xor      bl, bl
006F7EAA  33ed                     xor      ebp, ebp
006F7EAC  85c9                     test     ecx, ecx
006F7EAE  742a                     je       0x6f7eda
006F7EB0  8b11                     mov      edx, dword ptr [ecx]
006F7EB2  ff9284000000             call     dword ptr [edx + 0x84]
006F7EB8  8a88e4050000             mov      cl, byte ptr [eax + 0x5e4]
006F7EBE  84c9                     test     cl, cl
006F7EC0  7418                     je       0x6f7eda
006F7EC2  8bcf                     mov      ecx, edi
006F7EC4  e9745e5300               jmp      0xc2dd3d
006F7EC9  90                       nop      
006F7ECA  90                       nop      
006F7ECB  90                       nop      
006F7ECC  90                       nop      
006F7ECD  90                       nop      
006F7ECE  85c0                     test     eax, eax
006F7ED0  7408                     je       0x6f7eda
006F7ED2  8ba81c020000             mov      ebp, dword ptr [eax + 0x21c]
006F7ED8  b301                     mov      bl, 1
006F7EDA  8b17                     mov      edx, dword ptr [edi]
006F7EDC  8bcf                     mov      ecx, edi
006F7EDE  ff522c                   call     dword ptr [edx + 0x2c]
006F7EE1  83f80f                   cmp      eax, 0xf
006F7EE4  750e                     jne      0x6f7ef4
006F7EE6  8a87d8060000             mov      al, byte ptr [edi + 0x6d8]
006F7EEC  84c0                     test     al, al
006F7EEE  0f85f5000000             jne      0x6f7fe9
006F7EF4  8b07                     mov      eax, dword ptr [edi]
006F7EF6  8bcf                     mov      ecx, edi
006F7EF8  ff9084000000             call     dword ptr [eax + 0x84]
006F7EFE  8a88c0060000             mov      cl, byte ptr [eax + 0x6c0]
006F7F04  84c9                     test     cl, cl
006F7F06  0f85dd000000             jne      0x6f7fe9
006F7F0C  8a8798020000             mov      al, byte ptr [edi + 0x298]
006F7F12  84c0                     test     al, al
006F7F14  0f85cf000000             jne      0x6f7fe9
006F7F1A  84db                     test     bl, bl
006F7F1C  0f85cb000000             jne      0x6f7fed
006F7F22  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F7F28  56                       push     esi
006F7F29  e8621be0ff               call     0x4f9a90
006F7F2E  84c0                     test     al, al
006F7F30  0f84cb000000             je       0x6f8001
006F7F36  6aff                     push     -1
006F7F38  8bcf                     mov      ecx, edi
006F7F3A  e831baffff               call     0x6f3970
006F7F3F  85c0                     test     eax, eax
006F7F41  7c0c                     jl       0x6f7f4f
006F7F43  8a442413                 mov      al, byte ptr [esp + 0x13]
006F7F47  84c0                     test     al, al
006F7F49  0f84000a0000             je       0x6f894f
006F7F4F  8bce                     mov      ecx, esi
006F7F51  e80addefff               call     0x5f5c60
006F7F56  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
006F7F5C  dc99f8160000             fcomp    qword ptr [ecx + 0x16f8]
006F7F62  dfe0                     fnstsw   ax
006F7F64  f6c440                   test     ah, 0x40
006F7F67  0f85e2090000             jne      0x6f894f
006F7F6D  8b16                     mov      edx, dword ptr [esi]
006F7F6F  8bce                     mov      ecx, esi
006F7F71  ff522c                   call     dword ptr [edx + 0x2c]
006F7F74  83f802                   cmp      eax, 2
006F7F77  754c                     jne      0x6f7fc5
006F7F79  8b07                     mov      eax, dword ptr [edi]
006F7F7B  8bcf                     mov      ecx, edi
006F7F7D  ff502c                   call     dword ptr [eax + 0x2c]
006F7F80  83f801                   cmp      eax, 1
006F7F83  7540                     jne      0x6f7fc5
006F7F85  8b16                     mov      edx, dword ptr [esi]
006F7F87  8bce                     mov      ecx, esi
006F7F89  ff92c8010000             call     dword ptr [edx + 0x1c8]
006F7F8F  85c0                     test     eax, eax
006F7F91  0f8fb8090000             jg       0x6f894f
006F7F97  8b06                     mov      eax, dword ptr [esi]
006F7F99  8d4c2424                 lea      ecx, [esp + 0x24]
006F7F9D  51                       push     ecx
006F7F9E  8bce                     mov      ecx, esi
006F7FA0  ff5048                   call     dword ptr [eax + 0x48]
006F7FA3  50                       push     eax
006F7FA4  b9e8f78700               mov      ecx, 0x87f7e8
006F7FA9  e882d7e6ff               call     0x565730
006F7FAE  8bc8                     mov      ecx, eax
006F7FB0  e86b45d8ff               call     0x47c520
006F7FB5  eb4a                     jmp      0x6f8001
006F7FB7  90                       nop      
006F7FB8  90                       nop      
006F7FB9  5f                       pop      edi
006F7FBA  5e                       pop      esi
006F7FBB  5d                       pop      ebp
006F7FBC  32c0                     xor      al, al
006F7FBE  5b                       pop      ebx
006F7FBF  83c42c                   add      esp, 0x2c
006F7FC2  c21c00                   ret      0x1c
006F7FC5  8b17                     mov      edx, dword ptr [edi]
006F7FC7  8bcf                     mov      ecx, edi
006F7FC9  ff522c                   call     dword ptr [edx + 0x2c]
006F7FCC  83f801                   cmp      eax, 1
006F7FCF  7530                     jne      0x6f8001
006F7FD1  8b06                     mov      eax, dword ptr [esi]
006F7FD3  8bce                     mov      ecx, esi
006F7FD5  ff9080000000             call     dword ptr [eax + 0x80]
006F7FDB  84c0                     test     al, al
006F7FDD  7522                     jne      0x6f8001
006F7FDF  5f                       pop      edi
006F7FE0  5e                       pop      esi
006F7FE1  5d                       pop      ebp
006F7FE2  5b                       pop      ebx
006F7FE3  83c42c                   add      esp, 0x2c
006F7FE6  c21c00                   ret      0x1c
006F7FE9  84db                     test     bl, bl
006F7FEB  7414                     je       0x6f8001
006F7FED  85ed                     test     ebp, ebp
006F7FEF  7410                     je       0x6f8001
006F7FF1  56                       push     esi
006F7FF2  8bcd                     mov      ecx, ebp
006F7FF4  e8971ae0ff               call     0x4f9a90
006F7FF9  84c0                     test     al, al
006F7FFB  0f854e090000             jne      0x6f894f
006F8001  3bfe                     cmp      edi, esi
006F8003  0f8446090000             je       0x6f894f
006F8009  8b0d30b2a800             mov      ecx, dword ptr [0xa8b230]
006F800F  8b01                     mov      eax, dword ptr [ecx]
006F8011  f6c408                   test     ah, 8
006F8014  7433                     je       0x6f8049
006F8016  8b16                     mov      edx, dword ptr [esi]
006F8018  8bce                     mov      ecx, esi
006F801A  ff9288000000             call     dword ptr [edx + 0x88]
006F8020  8b2de0718800             mov      ebp, dword ptr [0x8871e0]
006F8026  33c9                     xor      ecx, ecx
006F8028  8b954c0b0000             mov      edx, dword ptr [ebp + 0xb4c]
006F802E  85d2                     test     edx, edx
006F8030  7e17                     jle      0x6f8049
006F8032  8bad400b0000             mov      ebp, dword ptr [ebp + 0xb40]
006F8038  394500                   cmp      dword ptr [ebp], eax
006F803B  0f840e090000             je       0x6f894f
006F8041  41                       inc      ecx
006F8042  83c504                   add      ebp, 4
006F8045  3bca                     cmp      ecx, edx
006F8047  7cef                     jl       0x6f8038
006F8049  8b06                     mov      eax, dword ptr [esi]
006F804B  8bce                     mov      ecx, esi
006F804D  ff5054                   call     dword ptr [eax + 0x54]
006F8050  8b16                     mov      edx, dword ptr [esi]
006F8052  84c0                     test     al, al
006F8054  0f849a000000             je       0x6f80f4
006F805A  8d442424                 lea      eax, [esp + 0x24]
006F805E  8bce                     mov      ecx, esi
006F8060  50                       push     eax
006F8061  ff5248                   call     dword ptr [edx + 0x48]
006F8064  8b17                     mov      edx, dword ptr [edi]
006F8066  8be8                     mov      ebp, eax
006F8068  8d442418                 lea      eax, [esp + 0x18]
006F806C  8bcf                     mov      ecx, edi
006F806E  50                       push     eax
006F806F  ff5248                   call     dword ptr [edx + 0x48]
006F8072  8b4d00                   mov      ecx, dword ptr [ebp]
006F8075  8b28                     mov      ebp, dword ptr [eax]
006F8077  8b16                     mov      edx, dword ptr [esi]
006F8079  2bcd                     sub      ecx, ebp
006F807B  894c244c                 mov      dword ptr [esp + 0x4c], ecx
006F807F  8d442424                 lea      eax, [esp + 0x24]
006F8083  db44244c                 fild     dword ptr [esp + 0x4c]
006F8087  50                       push     eax
006F8088  8bce                     mov      ecx, esi
006F808A  dd5c241c                 fstp     qword ptr [esp + 0x1c]
006F808E  ff5248                   call     dword ptr [edx + 0x48]
006F8091  8b17                     mov      edx, dword ptr [edi]
006F8093  8bd8                     mov      ebx, eax
006F8095  8d442430                 lea      eax, [esp + 0x30]
006F8099  8bcf                     mov      ecx, edi
006F809B  50                       push     eax
006F809C  ff5248                   call     dword ptr [edx + 0x48]
006F809F  8b4b04                   mov      ecx, dword ptr [ebx + 4]
006F80A2  8b6804                   mov      ebp, dword ptr [eax + 4]
006F80A5  2bcd                     sub      ecx, ebp
006F80A7  83ec08                   sub      esp, 8
006F80AA  894c2454                 mov      dword ptr [esp + 0x54], ecx
006F80AE  db442454                 fild     dword ptr [esp + 0x54]
006F80B2  d9c0                     fld      st(0)
006F80B4  d8c9                     fmul     st(1)
006F80B6  dd442420                 fld      qword ptr [esp + 0x20]
006F80BA  dc4c2420                 fmul     qword ptr [esp + 0x20]
006F80BE  dec1                     faddp    st(1)
006F80C0  dd1c24                   fstp     qword ptr [esp]
006F80C3  ddd8                     fstp     st(0)
006F80C5  e8762bddff               call     0x4cac40
006F80CA  83c408                   add      esp, 8
006F80CD  e82ede0c00               call     0x7c5f00
006F80D2  8be8                     mov      ebp, eax
006F80D4  8b442448                 mov      eax, dword ptr [esp + 0x48]
006F80D8  85c0                     test     eax, eax
006F80DA  0f8e98000000             jle      0x6f8178
006F80E0  3be8                     cmp      ebp, eax
006F80E2  0f8e8e000000             jle      0x6f8176
006F80E8  5f                       pop      edi
006F80E9  5e                       pop      esi
006F80EA  5d                       pop      ebp
006F80EB  32c0                     xor      al, al
006F80ED  5b                       pop      ebx
006F80EE  83c42c                   add      esp, 0x2c
006F80F1  c21c00                   ret      0x1c
006F80F4  8d442430                 lea      eax, [esp + 0x30]
006F80F8  8bce                     mov      ecx, esi
006F80FA  50                       push     eax
006F80FB  ff5248                   call     dword ptr [edx + 0x48]
006F80FE  8b17                     mov      edx, dword ptr [edi]
006F8100  8be8                     mov      ebp, eax
006F8102  8d442424                 lea      eax, [esp + 0x24]
006F8106  8bcf                     mov      ecx, edi
006F8108  50                       push     eax
006F8109  ff5248                   call     dword ptr [edx + 0x48]
006F810C  8b08                     mov      ecx, dword ptr [eax]
006F810E  8b5500                   mov      edx, dword ptr [ebp]
006F8111  8b5d04                   mov      ebx, dword ptr [ebp + 4]
006F8114  2bca                     sub      ecx, edx
006F8116  8b5004                   mov      edx, dword ptr [eax + 4]
006F8119  8b4008                   mov      eax, dword ptr [eax + 8]
006F811C  894c2418                 mov      dword ptr [esp + 0x18], ecx
006F8120  8b4d08                   mov      ecx, dword ptr [ebp + 8]
006F8123  2bd3                     sub      edx, ebx
006F8125  2bc1                     sub      eax, ecx
006F8127  8954241c                 mov      dword ptr [esp + 0x1c], edx
006F812B  89442420                 mov      dword ptr [esp + 0x20], eax
006F812F  db44241c                 fild     dword ptr [esp + 0x1c]
006F8133  db442420                 fild     dword ptr [esp + 0x20]
006F8137  db442418                 fild     dword ptr [esp + 0x18]
006F813B  83ec08                   sub      esp, 8
006F813E  d9c0                     fld      st(0)
006F8140  d8c9                     fmul     st(1)
006F8142  d9c2                     fld      st(2)
006F8144  d8cb                     fmul     st(3)
006F8146  dec1                     faddp    st(1)
006F8148  d9c3                     fld      st(3)
006F814A  d8cc                     fmul     st(4)
006F814C  dec1                     faddp    st(1)
006F814E  dd1c24                   fstp     qword ptr [esp]
006F8151  ddd8                     fstp     st(0)
006F8153  ddd8                     fstp     st(0)
006F8155  ddd8                     fstp     st(0)
006F8157  e8e42addff               call     0x4cac40
006F815C  83c408                   add      esp, 8
006F815F  e89cdd0c00               call     0x7c5f00
006F8164  8be8                     mov      ebp, eax
006F8166  8b442448                 mov      eax, dword ptr [esp + 0x48]
006F816A  85c0                     test     eax, eax
006F816C  7e0a                     jle      0x6f8178
006F816E  3be8                     cmp      ebp, eax
006F8170  0f8fd9070000             jg       0x6f894f
006F8176  85c0                     test     eax, eax
006F8178  7544                     jne      0x6f81be
006F817A  8b17                     mov      edx, dword ptr [edi]
006F817C  8bcf                     mov      ecx, edi
006F817E  ff92ac020000             call     dword ptr [edx + 0x2ac]
006F8184  84c0                     test     al, al
006F8186  751e                     jne      0x6f81a6
006F8188  8b07                     mov      eax, dword ptr [edi]
006F818A  8bcf                     mov      ecx, edi
006F818C  ff9084000000             call     dword ptr [eax + 0x84]
006F8192  3ba8b8050000             cmp      ebp, dword ptr [eax + 0x5b8]
006F8198  7e24                     jle      0x6f81be
006F819A  5f                       pop      edi
006F819B  5e                       pop      esi
006F819C  5d                       pop      ebp
006F819D  32c0                     xor      al, al
006F819F  5b                       pop      ebx
006F81A0  83c42c                   add      esp, 0x2c
006F81A3  c21c00                   ret      0x1c
006F81A6  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F81AA  8b17                     mov      edx, dword ptr [edi]
006F81AC  50                       push     eax
006F81AD  56                       push     esi
006F81AE  8bcf                     mov      ecx, edi
006F81B0  ff92a8030000             call     dword ptr [edx + 0x3a8]
006F81B6  84c0                     test     al, al
006F81B8  0f8491070000             je       0x6f894f
006F81BE  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F81C4  e82735e1ff               call     0x50b6f0
006F81C9  84c0                     test     al, al
006F81CB  742d                     je       0x6f81fa
006F81CD  8a861a040000             mov      al, byte ptr [esi + 0x41a]
006F81D3  84c0                     test     al, al
006F81D5  7523                     jne      0x6f81fa
006F81D7  8a861b040000             mov      al, byte ptr [esi + 0x41b]
006F81DD  84c0                     test     al, al
006F81DF  7519                     jne      0x6f81fa
006F81E1  a138b2a800               mov      eax, dword ptr [0xa8b238]
006F81E6  85c0                     test     eax, eax
006F81E8  7510                     jne      0x6f81fa
006F81EA  8b16                     mov      edx, dword ptr [esi]
006F81EC  8bce                     mov      ecx, esi
006F81EE  ff522c                   call     dword ptr [edx + 0x2c]
006F81F1  83f802                   cmp      eax, 2
006F81F4  0f8555070000             jne      0x6f894f
006F81FA  8b06                     mov      eax, dword ptr [esi]
006F81FC  8bce                     mov      ecx, esi
006F81FE  ff502c                   call     dword ptr [eax + 0x2c]
006F8201  83f806                   cmp      eax, 6
006F8204  7514                     jne      0x6f821a
006F8206  8b8e20050000             mov      ecx, dword ptr [esi + 0x520]
006F820C  8a8101170000             mov      al, byte ptr [ecx + 0x1701]
006F8212  84c0                     test     al, al
006F8214  0f8535070000             jne      0x6f894f
006F821A  8b16                     mov      edx, dword ptr [esi]
006F821C  8bce                     mov      ecx, esi
006F821E  ff522c                   call     dword ptr [edx + 0x2c]
006F8221  ba01000000               mov      edx, 1
006F8226  8bc8                     mov      ecx, eax
006F8228  d3e2                     shl      edx, cl
006F822A  8944244c                 mov      dword ptr [esp + 0x4c], eax
006F822E  8b442444                 mov      eax, dword ptr [esp + 0x44]
006F8232  85d0                     test     eax, edx
006F8234  751a                     jne      0x6f8250
006F8236  a802                     test     al, 2
006F8238  0f8411070000             je       0x6f894f
006F823E  8b06                     mov      eax, dword ptr [esi]
006F8240  8bce                     mov      ecx, esi
006F8242  ff9080000000             call     dword ptr [eax + 0x80]
006F8248  84c0                     test     al, al
006F824A  0f84ff060000             je       0x6f894f
006F8250  8b16                     mov      edx, dword ptr [esi]
006F8252  8bce                     mov      ecx, esi
006F8254  ff9284000000             call     dword ptr [edx + 0x84]
006F825A  8be8                     mov      ebp, eax
006F825C  896c2454                 mov      dword ptr [esp + 0x54], ebp
006F8260  8a8531020000             mov      al, byte ptr [ebp + 0x231]
006F8266  84c0                     test     al, al
006F8268  0f84e1060000             je       0x6f894f
006F826E  e9f5715300               jmp      0xc2f468
006F8273  85c0                     test     eax, eax
006F8275  0f84e9000000             je       0x6f8364
006F827B  8b861c020000             mov      eax, dword ptr [esi + 0x21c]
006F8281  8b4834                   mov      ecx, dword ptr [eax + 0x34]
006F8284  e9377e5300               jmp      0xc300c0
006F8289  90                       nop      
006F828A  90                       nop      
006F828B  90                       nop      
006F828C  90                       nop      
006F828D  90                       nop      
006F828E  90                       nop      
006F828F  90                       nop      
006F8290  90                       nop      
006F8291  90                       nop      
006F8292  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F8298  e89334e1ff               call     0x50b730
006F829D  84c0                     test     al, al
006F829F  0f85aa060000             jne      0x6f894f
006F82A5  8b16                     mov      edx, dword ptr [esi]
006F82A7  8bce                     mov      ecx, esi
006F82A9  ff522c                   call     dword ptr [edx + 0x2c]
006F82AC  83f806                   cmp      eax, 6
006F82AF  0f859a060000             jne      0x6f894f
006F82B5  8b07                     mov      eax, dword ptr [edi]
006F82B7  8bcf                     mov      ecx, edi
006F82B9  ff502c                   call     dword ptr [eax + 0x2c]
006F82BC  83f80f                   cmp      eax, 0xf
006F82BF  0f858a060000             jne      0x6f894f
006F82C5  8b87d4050000             mov      eax, dword ptr [edi + 0x5d4]
006F82CB  c644244800               mov      byte ptr [esp + 0x48], 0
006F82D0  85c0                     test     eax, eax
006F82D2  7412                     je       0x6f82e6
006F82D4  8b4824                   mov      ecx, dword ptr [eax + 0x24]
006F82D7  8a81f6000000             mov      al, byte ptr [ecx + 0xf6]
006F82DD  84c0                     test     al, al
006F82DF  7405                     je       0x6f82e6
006F82E1  c644244801               mov      byte ptr [esp + 0x48], 1
006F82E6  8b9620050000             mov      edx, dword ptr [esi + 0x520]
006F82EC  8a8252150000             mov      al, byte ptr [edx + 0x1552]
006F82F2  84c0                     test     al, al
006F82F4  7424                     je       0x6f831a
006F82F6  8b87c0060000             mov      eax, dword ptr [edi + 0x6c0]
006F82FC  8a88c30e0000             mov      cl, byte ptr [eax + 0xec3]
006F8302  84c9                     test     cl, cl
006F8304  7414                     je       0x6f831a
006F8306  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F830C  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F8312  3bc8                     cmp      ecx, eax
006F8314  7404                     je       0x6f831a
006F8316  b301                     mov      bl, 1
006F8318  eb02                     jmp      0x6f831c
006F831A  32db                     xor      bl, bl
006F831C  8b97c0060000             mov      edx, dword ptr [edi + 0x6c0]
006F8322  8a82b40e0000             mov      al, byte ptr [edx + 0xeb4]
006F8328  84c0                     test     al, al
006F832A  7410                     je       0x6f833c
006F832C  57                       push     edi
006F832D  8bce                     mov      ecx, esi
006F832F  e8acf9d5ff               call     0x457ce0
006F8334  84c0                     test     al, al
006F8336  7404                     je       0x6f833c
006F8338  b001                     mov      al, 1
006F833A  eb02                     jmp      0x6f833e
006F833C  32c0                     xor      al, al
006F833E  8b0d38b2a800             mov      ecx, dword ptr [0xa8b238]
006F8344  85c9                     test     ecx, ecx
006F8346  0f8403060000             je       0x6f894f
006F834C  8a4c2448                 mov      cl, byte ptr [esp + 0x48]
006F8350  84c9                     test     cl, cl
006F8352  0f85f7050000             jne      0x6f894f
006F8358  84db                     test     bl, bl
006F835A  7508                     jne      0x6f8364
006F835C  84c0                     test     al, al
006F835E  0f84eb050000             je       0x6f894f
006F8364  8a8532020000             mov      al, byte ptr [ebp + 0x232]
006F836A  84c0                     test     al, al
006F836C  0f8411010000             je       0x6f8483
006F8372  8b86c0020000             mov      eax, dword ptr [esi + 0x2c0]
006F8378  85c0                     test     eax, eax
006F837A  0f8503010000             jne      0x6f8483
006F8380  8a86c4020000             mov      al, byte ptr [esi + 0x2c4]
006F8386  84c0                     test     al, al
006F8388  0f85f5000000             jne      0x6f8483
006F838E  8b06                     mov      eax, dword ptr [esi]
006F8390  8bce                     mov      ecx, esi
006F8392  ff502c                   call     dword ptr [eax + 0x2c]
006F8395  83f806                   cmp      eax, 6
006F8398  7517                     jne      0x6f83b1
006F839A  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F83A0  8b5134                   mov      edx, dword ptr [ecx + 0x34]
006F83A3  8a82a6010000             mov      al, byte ptr [edx + 0x1a6]
006F83A9  84c0                     test     al, al
006F83AB  0f84d2000000             je       0x6f8483
006F83B1  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F83B7  e87433e1ff               call     0x50b730
006F83BC  84c0                     test     al, al
006F83BE  0f858b050000             jne      0x6f894f
006F83C4  8b06                     mov      eax, dword ptr [esi]
006F83C6  8bce                     mov      ecx, esi
006F83C8  ff502c                   call     dword ptr [eax + 0x2c]
006F83CB  83f806                   cmp      eax, 6
006F83CE  0f857b050000             jne      0x6f894f
006F83D4  8b17                     mov      edx, dword ptr [edi]
006F83D6  8bcf                     mov      ecx, edi
006F83D8  ff522c                   call     dword ptr [edx + 0x2c]
006F83DB  83f80f                   cmp      eax, 0xf
006F83DE  0f856b050000             jne      0x6f894f
006F83E4  8b87d4050000             mov      eax, dword ptr [edi + 0x5d4]
006F83EA  c644244800               mov      byte ptr [esp + 0x48], 0
006F83EF  85c0                     test     eax, eax
006F83F1  7412                     je       0x6f8405
006F83F3  8b4024                   mov      eax, dword ptr [eax + 0x24]
006F83F6  8a88f6000000             mov      cl, byte ptr [eax + 0xf6]
006F83FC  84c9                     test     cl, cl
006F83FE  7405                     je       0x6f8405
006F8400  c644244801               mov      byte ptr [esp + 0x48], 1
006F8405  8b8e20050000             mov      ecx, dword ptr [esi + 0x520]
006F840B  8a8152150000             mov      al, byte ptr [ecx + 0x1552]
006F8411  84c0                     test     al, al
006F8413  7424                     je       0x6f8439
006F8415  8b97c0060000             mov      edx, dword ptr [edi + 0x6c0]
006F841B  8a82c30e0000             mov      al, byte ptr [edx + 0xec3]
006F8421  84c0                     test     al, al
006F8423  7414                     je       0x6f8439
006F8425  8b861c020000             mov      eax, dword ptr [esi + 0x21c]
006F842B  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F8431  3bc1                     cmp      eax, ecx
006F8433  7404                     je       0x6f8439
006F8435  b301                     mov      bl, 1
006F8437  eb02                     jmp      0x6f843b
006F8439  32db                     xor      bl, bl
006F843B  8b8fc0060000             mov      ecx, dword ptr [edi + 0x6c0]
006F8441  8a81b40e0000             mov      al, byte ptr [ecx + 0xeb4]
006F8447  84c0                     test     al, al
006F8449  7410                     je       0x6f845b
006F844B  57                       push     edi
006F844C  8bce                     mov      ecx, esi
006F844E  e88df8d5ff               call     0x457ce0
006F8453  84c0                     test     al, al
006F8455  7404                     je       0x6f845b
006F8457  b001                     mov      al, 1
006F8459  eb02                     jmp      0x6f845d
006F845B  32c0                     xor      al, al
006F845D  8b0d38b2a800             mov      ecx, dword ptr [0xa8b238]
006F8463  85c9                     test     ecx, ecx
006F8465  0f84e4040000             je       0x6f894f
006F846B  8a4c2448                 mov      cl, byte ptr [esp + 0x48]
006F846F  84c9                     test     cl, cl
006F8471  0f85d8040000             jne      0x6f894f
006F8477  84db                     test     bl, bl
006F8479  7508                     jne      0x6f8483
006F847B  84c0                     test     al, al
006F847D  0f84cc040000             je       0x6f894f
006F8483  8b6c2454                 mov      ebp, dword ptr [esp + 0x54]
006F8487  8a85940c0000             mov      al, byte ptr [ebp + 0xc94]
006F848D  84c0                     test     al, al
006F848F  7420                     je       0x6f84b1
006F8491  8b17                     mov      edx, dword ptr [edi]
006F8493  8bcf                     mov      ecx, edi
006F8495  ff522c                   call     dword ptr [edx + 0x2c]
006F8498  83f80f                   cmp      eax, 0xf
006F849B  7514                     jne      0x6f84b1
006F849D  8b87c0060000             mov      eax, dword ptr [edi + 0x6c0]
006F84A3  8a88c60e0000             mov      cl, byte ptr [eax + 0xec6]
006F84A9  84c9                     test     cl, cl
006F84AB  0f859e040000             jne      0x6f894f
006F84B1  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F84B7  8b16                     mov      edx, dword ptr [esi]
006F84B9  50                       push     eax
006F84BA  8bce                     mov      ecx, esi
006F84BC  ff92c8000000             call     dword ptr [edx + 0xc8]
006F84C2  84c0                     test     al, al
006F84C4  0f8487000000             je       0x6f8551
006F84CA  8b17                     mov      edx, dword ptr [edi]
006F84CC  8bcf                     mov      ecx, edi
006F84CE  ff9284000000             call     dword ptr [edx + 0x84]
006F84D4  8a88310d0000             mov      cl, byte ptr [eax + 0xd31]
006F84DA  84c9                     test     cl, cl
006F84DC  7573                     jne      0x6f8551
006F84DE  8b96ec010000             mov      edx, dword ptr [esi + 0x1ec]
006F84E4  8b86f4010000             mov      eax, dword ptr [esi + 0x1f4]
006F84EA  83faff                   cmp      edx, -1
006F84ED  7412                     je       0x6f8501
006F84EF  8b0d84eda800             mov      ecx, dword ptr [0xa8ed84]
006F84F5  2bca                     sub      ecx, edx
006F84F7  3bc8                     cmp      ecx, eax
006F84F9  0f8d50040000             jge      0x6f894f
006F84FF  2bc1                     sub      eax, ecx
006F8501  85c0                     test     eax, eax
006F8503  0f8446040000             je       0x6f894f
006F8509  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F850F  e81c32e1ff               call     0x50b730
006F8514  84c0                     test     al, al
006F8516  0f8533040000             jne      0x6f894f
006F851C  a130b2a800               mov      eax, dword ptr [0xa8b230]
006F8521  6a63                     push     0x63
006F8523  6a00                     push     0
006F8525  8d8818020000             lea      ecx, [eax + 0x218]
006F852B  e8b042f6ff               call     0x65c7e0
006F8530  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F8536  8b9184010000             mov      edx, dword ptr [ecx + 0x184]
006F853C  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
006F8542  8b89140e0000             mov      ecx, dword ptr [ecx + 0xe14]
006F8548  3b0491                   cmp      eax, dword ptr [ecx + edx*4]
006F854B  0f8ffe030000             jg       0x6f894f
006F8551  8b442440                 mov      eax, dword ptr [esp + 0x40]
006F8555  bb00010000               mov      ebx, 0x100
006F855A  85c3                     test     ebx, eax
006F855C  7413                     je       0x6f8571
006F855E  8b16                     mov      edx, dword ptr [esi]
006F8560  8bce                     mov      ecx, esi
006F8562  ff523c                   call     dword ptr [edx + 0x3c]
006F8565  5f                       pop      edi
006F8566  5e                       pop      esi
006F8567  5d                       pop      ebp
006F8568  32c0                     xor      al, al
006F856A  5b                       pop      ebx
006F856B  83c42c                   add      esp, 0x2c
006F856E  c21c00                   ret      0x1c
006F8571  f6c402                   test     ah, 2
006F8574  7419                     je       0x6f858f
006F8576  837c244c06               cmp      dword ptr [esp + 0x4c], 6
006F857B  0f85ce030000             jne      0x6f894f
006F8581  8a8572150000             mov      al, byte ptr [ebp + 0x1572]
006F8587  84c0                     test     al, al
006F8589  0f84c0030000             je       0x6f894f
006F858F  85ff                     test     edi, edi
006F8591  7418                     je       0x6f85ab
006F8593  8a4714                   mov      al, byte ptr [edi + 0x14]
006F8596  c0e802                   shr      al, 2
006F8599  2401                     and      al, 1
006F859B  88442448                 mov      byte ptr [esp + 0x48], al
006F859F  740a                     je       0x6f85ab
006F85A1  8b87d4050000             mov      eax, dword ptr [edi + 0x5d4]
006F85A7  85c0                     test     eax, eax
006F85A9  7559                     jne      0x6f8604
006F85AB  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F85B1  e87a31e1ff               call     0x50b730
006F85B6  84c0                     test     al, al
006F85B8  744a                     je       0x6f8604
006F85BA  8b16                     mov      edx, dword ptr [esi]
006F85BC  8bce                     mov      ecx, esi
006F85BE  ff9280000000             call     dword ptr [edx + 0x80]
006F85C4  84c0                     test     al, al
006F85C6  753c                     jne      0x6f8604
006F85C8  837c244c06               cmp      dword ptr [esp + 0x4c], 6
006F85CD  7535                     jne      0x6f8604
006F85CF  8b06                     mov      eax, dword ptr [esi]
006F85D1  8bce                     mov      ecx, esi
006F85D3  ff90f4030000             call     dword ptr [eax + 0x3f4]
006F85D9  85c0                     test     eax, eax
006F85DB  7413                     je       0x6f85f0
006F85DD  833800                   cmp      dword ptr [eax], 0
006F85E0  740e                     je       0x6f85f0
006F85E2  8b16                     mov      edx, dword ptr [esi]
006F85E4  8bce                     mov      ecx, esi
006F85E6  ff92c0020000             call     dword ptr [edx + 0x2c0]
006F85EC  85c0                     test     eax, eax
006F85EE  7514                     jne      0x6f8604
006F85F0  8a442413                 mov      al, byte ptr [esp + 0x13]
006F85F4  84c0                     test     al, al
006F85F6  7514                     jne      0x6f860c
006F85F8  e90e5e5300               jmp      0xc2e40b
006F85FD  5b                       pop      ebx
006F85FE  83c42c                   add      esp, 0x2c
006F8601  c21c00                   ret      0x1c
006F8604  8a442413                 mov      al, byte ptr [esp + 0x13]
006F8608  84c0                     test     al, al
006F860A  7461                     je       0x6f866d
006F860C  8b06                     mov      eax, dword ptr [esi]
006F860E  8bce                     mov      ecx, esi
006F8610  ff502c                   call     dword ptr [eax + 0x2c]
006F8613  83f806                   cmp      eax, 6
006F8616  0f8533030000             jne      0x6f894f
006F861C  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8622  51                       push     ecx
006F8623  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F8629  e82214e0ff               call     0x4f9a50
006F862E  84c0                     test     al, al
006F8630  743b                     je       0x6f866d
006F8632  8bce                     mov      ecx, esi
006F8634  e827d6efff               call     0x5f5c60
006F8639  8b15e0718800             mov      edx, dword ptr [0x8871e0]
006F863F  dc9a08170000             fcomp    qword ptr [edx + 0x1708]
006F8645  dfe0                     fnstsw   ax
006F8647  f6c441                   test     ah, 0x41
006F864A  0f84ff020000             je       0x6f894f
006F8650  8b8e20050000             mov      ecx, dword ptr [esi + 0x520]
006F8656  8b971c020000             mov      edx, dword ptr [edi + 0x21c]
006F865C  52                       push     edx
006F865D  8b01                     mov      eax, dword ptr [ecx]
006F865F  ff9084000000             call     dword ptr [eax + 0x84]
006F8665  85c0                     test     eax, eax
006F8667  0f84e2020000             je       0x6f894f
006F866D  f644244040               test     byte ptr [esp + 0x40], 0x40
006F8672  740e                     je       0x6f8682
006F8674  8b8500080000             mov      eax, dword ptr [ebp + 0x800]
006F867A  85c0                     test     eax, eax
006F867C  0f84cd020000             je       0x6f894f
006F8682  8d879c000000             lea      eax, [edi + 0x9c]
006F8688  8b8f9c000000             mov      ecx, dword ptr [edi + 0x9c]
006F868E  894c2418                 mov      dword ptr [esp + 0x18], ecx
006F8692  8d4c2418                 lea      ecx, [esp + 0x18]
006F8696  8b5004                   mov      edx, dword ptr [eax + 4]
006F8699  51                       push     ecx
006F869A  b9e8f78700               mov      ecx, 0x87f7e8
006F869F  89542420                 mov      dword ptr [esp + 0x20], edx
006F86A3  8b4008                   mov      eax, dword ptr [eax + 8]
006F86A6  89442424                 mov      dword ptr [esp + 0x24], eax
006F86AA  e881d0e6ff               call     0x565730
006F86AF  8d969c000000             lea      edx, [esi + 0x9c]
006F86B5  8be8                     mov      ebp, eax
006F86B7  8b02                     mov      eax, dword ptr [edx]
006F86B9  89442424                 mov      dword ptr [esp + 0x24], eax
006F86BD  8d442424                 lea      eax, [esp + 0x24]
006F86C1  8b4a04                   mov      ecx, dword ptr [edx + 4]
006F86C4  50                       push     eax
006F86C5  894c242c                 mov      dword ptr [esp + 0x2c], ecx
006F86C9  b9e8f78700               mov      ecx, 0x87f7e8
006F86CE  8b5208                   mov      edx, dword ptr [edx + 8]
006F86D1  89542430                 mov      dword ptr [esp + 0x30], edx
006F86D5  e856d0e6ff               call     0x565730
006F86DA  859d40010000             test     dword ptr [ebp + 0x140], ebx
006F86E0  741c                     je       0x6f86fe
006F86E2  859840010000             test     dword ptr [eax + 0x140], ebx
006F86E8  7414                     je       0x6f86fe
006F86EA  8a8f8c000000             mov      cl, byte ptr [edi + 0x8c]
006F86F0  8a868c000000             mov      al, byte ptr [esi + 0x8c]
006F86F6  3ac8                     cmp      cl, al
006F86F8  0f8551020000             jne      0x6f894f
006F86FE  8b542458                 mov      edx, dword ptr [esp + 0x58]
006F8702  8bcf                     mov      ecx, edi
006F8704  52                       push     edx
006F8705  56                       push     esi
006F8706  e805460100               call     0x70cd10
006F870B  e8f0d70c00               call     0x7c5f00
006F8710  8b6c2450                 mov      ebp, dword ptr [esp + 0x50]
006F8714  8bcf                     mov      ecx, edi
006F8716  894500                   mov      dword ptr [ebp], eax
006F8719  8b07                     mov      eax, dword ptr [edi]
006F871B  ff9084000000             call     dword ptr [eax + 0x84]
006F8721  83b89403000001           cmp      dword ptr [eax + 0x394], 1
006F8728  7535                     jne      0x6f875f
006F872A  8b4670                   mov      eax, dword ptr [esi + 0x70]
006F872D  85c0                     test     eax, eax
006F872F  7f0a                     jg       0x6f873b
006F8731  8b4500                   mov      eax, dword ptr [ebp]
006F8734  99                       cdq      
006F8735  2bc2                     sub      eax, edx
006F8737  d1f8                     sar      eax, 1
006F8739  eb21                     jmp      0x6f875c
006F873B  8b16                     mov      edx, dword ptr [esi]
006F873D  8bce                     mov      ecx, esi
006F873F  ff9284000000             call     dword ptr [edx + 0x84]
006F8745  8b80a0000000             mov      eax, dword ptr [eax + 0xa0]
006F874B  8b4e70                   mov      ecx, dword ptr [esi + 0x70]
006F874E  99                       cdq      
006F874F  2bc2                     sub      eax, edx
006F8751  d1f8                     sar      eax, 1
006F8753  3bc8                     cmp      ecx, eax
006F8755  7f08                     jg       0x6f875f
006F8757  8b4500                   mov      eax, dword ptr [ebp]
006F875A  d1e0                     shl      eax, 1
006F875C  894500                   mov      dword ptr [ebp], eax
006F875F  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F8765  8a8849020000             mov      cl, byte ptr [eax + 0x249]
006F876B  84c9                     test     cl, cl
006F876D  7423                     je       0x6f8792
006F876F  8b8000560000             mov      eax, dword ptr [eax + 0x5600]
006F8775  83f8ff                   cmp      eax, -1
006F8778  7418                     je       0x6f8792
006F877A  8b152c02a800             mov      edx, dword ptr [0xa8022c]
006F8780  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8786  3b0c82                   cmp      ecx, dword ptr [edx + eax*4]
006F8789  7407                     je       0x6f8792
006F878B  c7450001000000           mov      dword ptr [ebp], 1
006F8792  8b542440                 mov      edx, dword ptr [esp + 0x40]
006F8796  8b5c244c                 mov      ebx, dword ptr [esp + 0x4c]
006F879A  f6c608                   test     dh, 8
006F879D  742d                     je       0x6f87cc
006F879F  8b4c2454                 mov      ecx, dword ptr [esp + 0x54]
006F87A3  83fb06                   cmp      ebx, 6
006F87A6  7528                     jne      0x6f87d0
006F87A8  8b81e00e0000             mov      eax, dword ptr [ecx + 0xee0]
006F87AE  85c0                     test     eax, eax
006F87B0  7e11                     jle      0x6f87c3
006F87B2  8d0480                   lea      eax, [eax + eax*4]
006F87B5  8d0480                   lea      eax, [eax + eax*4]
006F87B8  8d0480                   lea      eax, [eax + eax*4]
006F87BB  c1e003                   shl      eax, 3
006F87BE  014500                   add      dword ptr [ebp], eax
006F87C1  eb0d                     jmp      0x6f87d0
006F87C3  c7450000000000           mov      dword ptr [ebp], 0
006F87CA  eb04                     jmp      0x6f87d0
006F87CC  8b4c2454                 mov      ecx, dword ptr [esp + 0x54]
006F87D0  f6c680                   test     dh, 0x80
006F87D3  7426                     je       0x6f87fb
006F87D5  83fb06                   cmp      ebx, 6
006F87D8  0f8571010000             jne      0x6f894f
006F87DE  8b8180150000             mov      eax, dword ptr [ecx + 0x1580]
006F87E4  85c0                     test     eax, eax
006F87E6  0f8e63010000             jle      0x6f894f
006F87EC  8d0480                   lea      eax, [eax + eax*4]
006F87EF  8d0480                   lea      eax, [eax + eax*4]
006F87F2  8d0480                   lea      eax, [eax + eax*4]
006F87F5  c1e003                   shl      eax, 3
006F87F8  014500                   add      dword ptr [ebp], eax
006F87FB  f7c200000100             test     edx, 0x10000
006F8801  741e                     je       0x6f8821
006F8803  83fb06                   cmp      ebx, 6
006F8806  0f8543010000             jne      0x6f894f
006F880C  8a8152150000             mov      al, byte ptr [ecx + 0x1552]
006F8812  84c0                     test     al, al
006F8814  0f8435010000             je       0x6f894f
006F881A  814500e8030000           add      dword ptr [ebp], 0x3e8
006F8821  f6c610                   test     dh, 0x10
006F8824  7416                     je       0x6f883c
006F8826  83fb06                   cmp      ebx, 6
006F8829  7511                     jne      0x6f883c
006F882B  8b81b80e0000             mov      eax, dword ptr [ecx + 0xeb8]
006F8831  85c0                     test     eax, eax
006F8833  7507                     jne      0x6f883c
006F8835  c7450000000000           mov      dword ptr [ebp], 0
006F883C  f6c620                   test     dh, 0x20
006F883F  747e                     je       0x6f88bf
006F8841  8b16                     mov      edx, dword ptr [esi]
006F8843  8bce                     mov      ecx, esi
006F8845  ff522c                   call     dword ptr [edx + 0x2c]
006F8848  83f806                   cmp      eax, 6
006F884B  754e                     jne      0x6f889b
006F884D  8b06                     mov      eax, dword ptr [esi]
006F884F  8bce                     mov      ecx, esi
006F8851  ff502c                   call     dword ptr [eax + 0x2c]
006F8854  83e806                   sub      eax, 6
006F8857  f7d8                     neg      eax
006F8859  1bc0                     sbb      eax, eax
006F885B  f7d0                     not      eax
006F885D  23c6                     and      eax, esi
006F885F  8b8820050000             mov      ecx, dword ptr [eax + 0x520]
006F8865  8a817b150000             mov      al, byte ptr [ecx + 0x157b]
006F886B  84c0                     test     al, al
006F886D  742c                     je       0x6f889b
006F886F  8b16                     mov      edx, dword ptr [esi]
006F8871  8bce                     mov      ecx, esi
006F8873  ff522c                   call     dword ptr [edx + 0x2c]
006F8876  83e806                   sub      eax, 6
006F8879  f7d8                     neg      eax
006F887B  1bc0                     sbb      eax, eax
006F887D  f7d0                     not      eax
006F887F  23c6                     and      eax, esi
006F8881  8bc8                     mov      ecx, eax
006F8883  8b10                     mov      edx, dword ptr [eax]
006F8885  ff9208040000             call     dword ptr [edx + 0x408]
006F888B  85c0                     test     eax, eax
006F888D  7530                     jne      0x6f88bf
006F888F  5f                       pop      edi
006F8890  5e                       pop      esi
006F8891  5d                       pop      ebp
006F8892  32c0                     xor      al, al
006F8894  5b                       pop      ebx
006F8895  83c42c                   add      esp, 0x2c
006F8898  c21c00                   ret      0x1c
006F889B  8b06                     mov      eax, dword ptr [esi]
006F889D  8bce                     mov      ecx, esi
006F889F  ff90f4030000             call     dword ptr [eax + 0x3f4]
006F88A5  85c0                     test     eax, eax
006F88A7  0f84a2000000             je       0x6f894f
006F88AD  833800                   cmp      dword ptr [eax], 0
006F88B0  0f8499000000             je       0x6f894f
006F88B6  83fb06                   cmp      ebx, 6
006F88B9  0f8590000000             jne      0x6f894f
006F88BF  8b16                     mov      edx, dword ptr [esi]
006F88C1  8d442430                 lea      eax, [esp + 0x30]
006F88C5  50                       push     eax
006F88C6  8bce                     mov      ecx, esi
006F88C8  ff5248                   call     dword ptr [edx + 0x48]
006F88CB  8bc8                     mov      ecx, eax
006F88CD  8b01                     mov      eax, dword ptr [ecx]
006F88CF  99                       cdq      
006F88D0  81e2ff000000             and      edx, 0xff
006F88D6  03c2                     add      eax, edx
006F88D8  c1f808                   sar      eax, 8
006F88DB  6689442440               mov      word ptr [esp + 0x40], ax
006F88E0  8b4104                   mov      eax, dword ptr [ecx + 4]
006F88E3  99                       cdq      
006F88E4  81e2ff000000             and      edx, 0xff
006F88EA  03c2                     add      eax, edx
006F88EC  8d542448                 lea      edx, [esp + 0x48]
006F88F0  c1f808                   sar      eax, 8
006F88F3  6689442442               mov      word ptr [esp + 0x42], ax
006F88F8  8b4c2440                 mov      ecx, dword ptr [esp + 0x40]
006F88FC  894c2448                 mov      dword ptr [esp + 0x48], ecx
006F8900  52                       push     edx
006F8901  8bcf                     mov      ecx, edi
006F8903  e898f0ffff               call     0x6f79a0
006F8908  dc1518177e00             fcom     qword ptr [0x7e1718]
006F890E  dfe0                     fnstsw   ax
006F8910  f6c440                   test     ah, 0x40
006F8913  7511                     jne      0x6f8926
006F8915  db4500                   fild     dword ptr [ebp]
006F8918  d8c9                     fmul     st(1)
006F891A  e8e1d50c00               call     0x7c5f00
006F891F  ddd8                     fstp     st(0)
006F8921  894500                   mov      dword ptr [ebp], eax
006F8924  eb02                     jmp      0x6f8928
006F8926  ddd8                     fstp     st(0)
006F8928  8b4500                   mov      eax, dword ptr [ebp]
006F892B  85c0                     test     eax, eax
006F892D  7419                     je       0x6f8948
006F892F  83f801                   cmp      eax, 1
006F8932  7d05                     jge      0x6f8939
006F8934  b801000000               mov      eax, 1
006F8939  5f                       pop      edi
006F893A  894500                   mov      dword ptr [ebp], eax
006F893D  5e                       pop      esi
006F893E  5d                       pop      ebp
006F893F  b001                     mov      al, 1
006F8941  5b                       pop      ebx
006F8942  83c42c                   add      esp, 0x2c
006F8945  c21c00                   ret      0x1c
006F8948  c7450000000000           mov      dword ptr [ebp], 0
006F894F  5f                       pop      edi
006F8950  5e                       pop      esi
006F8951  5d                       pop      ebp
006F8952  32c0                     xor      al, al
006F8954  5b                       pop      ebx
006F8955  83c42c                   add      esp, 0x2c
006F8958  c21c00                   ret      0x1c
006F895B  90                       nop      
006F895C  90                       nop      
006F895D  90                       nop      
006F895E  90                       nop      
006F895F  90                       nop      
