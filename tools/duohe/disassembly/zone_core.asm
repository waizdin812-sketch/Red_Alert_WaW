00586990 53                       push     ebx
00586991 8b5c2408                 mov      ebx, dword ptr [esp + 8]
00586995 55                       push     ebp
00586996 56                       push     esi
00586997 8b6b10                   mov      ebp, dword ptr [ebx + 0x10]
0058699A 57                       push     edi
0058699B 4d                       dec      ebp
0058699C 8bf1                     mov      esi, ecx
0058699E 0f8899000000             js       0x586a3d
005869A4 8b4304                   mov      eax, dword ptr [ebx + 4]
005869A7 8d3cad00000000           lea      edi, [ebp*4]
005869AE 03c7                     add      eax, edi
005869B0 6a01                     push     1
005869B2 50                       push     eax
005869B3 8bce                     mov      ecx, esi
005869B5 e8a61affff               call     0x578460
005869BA 84c0                     test     al, al
005869BC 7478                     je       0x586a36
005869BE 8b4b04                   mov      ecx, dword ptr [ebx + 4]
005869C1 8b96f8000000             mov      edx, dword ptr [esi + 0xf8]
005869C7 8b86f4000000             mov      eax, dword ptr [esi + 0xf4]
005869CD 03cf                     add      ecx, edi
005869CF 8d440201                 lea      eax, [edx + eax + 1]
005869D3 0fbf5102                 movsx    edx, word ptr [ecx + 2]
005869D7 0fbf09                   movsx    ecx, word ptr [ecx]
005869DA 0fafc2                   imul     eax, edx
005869DD 03c1                     add      eax, ecx
005869DF 7904                     jns      0x5869e5
005869E1 33c0                     xor      eax, eax
005869E3 eb0a                     jmp      0x5869ef
005869E5 8b4e6c                   mov      ecx, dword ptr [esi + 0x6c]
005869E8 3bc1                     cmp      eax, ecx
005869EA 7c03                     jl       0x5869ef
005869EC 8d41ff                   lea      eax, [ecx - 1]
005869EF 8d1480                   lea      edx, [eax + eax*4]
005869F2 8b4670                   mov      eax, dword ptr [esi + 0x70]
005869F5 66c704500000             mov      word ptr [eax + edx*2], 0
005869FB 8b4304                   mov      eax, dword ptr [ebx + 4]
005869FE 03c7                     add      eax, edi
00586A00 0fbf4802                 movsx    ecx, word ptr [eax + 2]
00586A04 0fbf10                   movsx    edx, word ptr [eax]
00586A07 c1e109                   shl      ecx, 9
00586A0A 03ca                     add      ecx, edx
00586A0C 7815                     js       0x586a23
00586A0E 81f900000400             cmp      ecx, 0x40000
00586A14 7d0d                     jge      0x586a23
00586A16 8b1524f98700             mov      edx, dword ptr [0x87f924]
00586A1C 8b0c8a                   mov      ecx, dword ptr [edx + ecx*4]
00586A1F 85c9                     test     ecx, ecx
00586A21 750c                     jne      0x586a2f
00586A23 8b00                     mov      eax, dword ptr [eax]
00586A25 b94471ba00               mov      ecx, 0xba7144
00586A2A a36871ba00               mov      dword ptr [0xba7168], eax
00586A2F 6aff                     push     -1
00586A31 e87a68efff               call     0x47d2b0
00586A36 4d                       dec      ebp
00586A37 0f8967ffffff             jns      0x5869a4
00586A3D 8b7b10                   mov      edi, dword ptr [ebx + 0x10]
00586A40 4f                       dec      edi
00586A41 7867                     js       0x586aaa
00586A43 8b4b04                   mov      ecx, dword ptr [ebx + 4]
00586A46 8d442414                 lea      eax, [esp + 0x14]
00586A4A 6a01                     push     1
00586A4C 50                       push     eax
00586A4D 8b14b9                   mov      edx, dword ptr [ecx + edi*4]
00586A50 8bce                     mov      ecx, esi
00586A52 8954241c                 mov      dword ptr [esp + 0x1c], edx
00586A56 e8051affff               call     0x578460
00586A5B 84c0                     test     al, al
00586A5D 7448                     je       0x586aa7
00586A5F 8b8ef8000000             mov      ecx, dword ptr [esi + 0xf8]
00586A65 8b96f4000000             mov      edx, dword ptr [esi + 0xf4]
00586A6B 8d441101                 lea      eax, [ecx + edx + 1]
00586A6F 0fbf4c2416               movsx    ecx, word ptr [esp + 0x16]
00586A74 0fbf542414               movsx    edx, word ptr [esp + 0x14]
00586A79 0fafc1                   imul     eax, ecx
00586A7C 03c2                     add      eax, edx
00586A7E 7904                     jns      0x586a84
00586A80 33c0                     xor      eax, eax
00586A82 eb0a                     jmp      0x586a8e
00586A84 8b4e6c                   mov      ecx, dword ptr [esi + 0x6c]
00586A87 3bc1                     cmp      eax, ecx
00586A89 7c03                     jl       0x586a8e
00586A8B 8d41ff                   lea      eax, [ecx - 1]
00586A8E 8b4e70                   mov      ecx, dword ptr [esi + 0x70]
00586A91 8d0480                   lea      eax, [eax + eax*4]
00586A94 66833c4100               cmp      word ptr [ecx + eax*2], 0
00586A99 750c                     jne      0x586aa7
00586A9B 8d542414                 lea      edx, [esp + 0x14]
00586A9F 8bce                     mov      ecx, esi
00586AA1 52                       push     edx
00586AA2 e8a9daffff               call     0x584550
00586AA7 4f                       dec      edi
00586AA8 7999                     jns      0x586a43
00586AAA 5f                       pop      edi
00586AAB 5e                       pop      esi
00586AAC 5d                       pop      ebp
00586AAD 5b                       pop      ebx
00586AAE c20400                   ret      4
00586AB1 90                       nop      
00586AB2 90                       nop      
00586AB3 90                       nop      
00586AB4 90                       nop      
00586AB5 90                       nop      
00586AB6 90                       nop      
00586AB7 90                       nop      
00586AB8 90                       nop      
00586AB9 90                       nop      
00586ABA 90                       nop      
00586ABB 90                       nop      
00586ABC 90                       nop      
00586ABD 90                       nop      
00586ABE 90                       nop      
00586ABF 90                       nop      
00586AC0 83ec0c                   sub      esp, 0xc
00586AC3 8b442414                 mov      eax, dword ptr [esp + 0x14]
00586AC7 53                       push     ebx
00586AC8 8b99f4000000             mov      ebx, dword ptr [ecx + 0xf4]
00586ACE 55                       push     ebp
00586ACF 0fbf28                   movsx    ebp, word ptr [eax]
00586AD2 56                       push     esi
00586AD3 57                       push     edi
00586AD4 0fbf7802                 movsx    edi, word ptr [eax + 2]
00586AD8 f6c301                   test     bl, 1
00586ADB 895c2410                 mov      dword ptr [esp + 0x10], ebx
00586ADF 8bf5                     mov      esi, ebp
00586AE1 7405                     je       0x586ae8
00586AE3 2bf7                     sub      esi, edi
00586AE5 46                       inc      esi
00586AE6 eb02                     jmp      0x586aea
00586AE8 2bf7                     sub      esi, edi
00586AEA 8bc3                     mov      eax, ebx
00586AEC 2bfb                     sub      edi, ebx
00586AEE 99                       cdq      
00586AEF 2bc2                     sub      eax, edx
00586AF1 03fd                     add      edi, ebp
00586AF3 d1fe                     sar      esi, 1
00586AF5 d1f8                     sar      eax, 1
00586AF7 03f0                     add      esi, eax
00586AF9 8b81fc000000             mov      eax, dword ptr [ecx + 0xfc]
00586AFF 8ba900010000             mov      ebp, dword ptr [ecx + 0x100]
00586B05 2bf0                     sub      esi, eax
00586B07 8b8108010000             mov      eax, dword ptr [ecx + 0x108]
00586B0D 2bfd                     sub      edi, ebp
00586B0F 99                       cdq      
00586B10 2bc2                     sub      eax, edx
00586B12 89742414                 mov      dword ptr [esp + 0x14], esi
00586B16 8be8                     mov      ebp, eax
00586B18 8b8104010000             mov      eax, dword ptr [ecx + 0x104]
00586B1E 99                       cdq      
00586B1F 2bc2                     sub      eax, edx
00586B21 897c2418                 mov      dword ptr [esp + 0x18], edi
00586B25 8bd0                     mov      edx, eax
00586B27 8bc6                     mov      eax, esi
00586B29 d1fa                     sar      edx, 1
00586B2B 2bc2                     sub      eax, edx
00586B2D 89542424                 mov      dword ptr [esp + 0x24], edx
00586B31 99                       cdq      
00586B32 8bd8                     mov      ebx, eax
00586B34 8bc7                     mov      eax, edi
00586B36 d1fd                     sar      ebp, 1
00586B38 33da                     xor      ebx, edx
00586B3A 2bc5                     sub      eax, ebp
00586B3C 2bda                     sub      ebx, edx
00586B3E 99                       cdq      
00586B3F 33c2                     xor      eax, edx
00586B41 2bc2                     sub      eax, edx
00586B43 3bd8                     cmp      ebx, eax
00586B45 7d3a                     jge      0x586b81
00586B47 3b742424                 cmp      esi, dword ptr [esp + 0x24]
00586B4B 7d11                     jge      0x586b5e
00586B4D 8a542428                 mov      dl, byte ptr [esp + 0x28]
00586B51 33c0                     xor      eax, eax
00586B53 84d2                     test     dl, dl
00586B55 0f95c0                   setne    al
00586B58 8bf0                     mov      esi, eax
00586B5A 8bc7                     mov      eax, edi
00586B5C eb47                     jmp      0x586ba5
00586B5E 8a442428                 mov      al, byte ptr [esp + 0x28]
00586B62 84c0                     test     al, al
00586B64 740f                     je       0x586b75
00586B66 8b8104010000             mov      eax, dword ptr [ecx + 0x104]
00586B6C 8d70ff                   lea      esi, [eax - 1]
00586B6F 8b442418                 mov      eax, dword ptr [esp + 0x18]
00586B73 eb30                     jmp      0x586ba5
00586B75 8bb104010000             mov      esi, dword ptr [ecx + 0x104]
00586B7B 8b442418                 mov      eax, dword ptr [esp + 0x18]
00586B7F eb24                     jmp      0x586ba5
00586B81 3bfd                     cmp      edi, ebp
00586B83 7d0d                     jge      0x586b92
00586B85 8a542428                 mov      dl, byte ptr [esp + 0x28]
00586B89 33c0                     xor      eax, eax
00586B8B 84d2                     test     dl, dl
00586B8D 0f95c0                   setne    al
00586B90 eb0f                     jmp      0x586ba1
00586B92 8a442428                 mov      al, byte ptr [esp + 0x28]
00586B96 84c0                     test     al, al
00586B98 8b8108010000             mov      eax, dword ptr [ecx + 0x108]
00586B9E 7401                     je       0x586ba1
00586BA0 48                       dec      eax
00586BA1 8b742414                 mov      esi, dword ptr [esp + 0x14]
00586BA5 8b91fc000000             mov      edx, dword ptr [ecx + 0xfc]
00586BAB 8b8900010000             mov      ecx, dword ptr [ecx + 0x100]
00586BB1 03c1                     add      eax, ecx
00586BB3 03d6                     add      edx, esi
00586BB5 5f                       pop      edi
00586BB6 5e                       pop      esi
00586BB7 8d4801                   lea      ecx, [eax + 1]
00586BBA 5d                       pop      ebp
00586BBB d1f9                     sar      ecx, 1
00586BBD d1f8                     sar      eax, 1
00586BBF 03ca                     add      ecx, edx
00586BC1 2bc2                     sub      eax, edx
00586BC3 8b542404                 mov      edx, dword ptr [esp + 4]
00586BC7 66894c241c               mov      word ptr [esp + 0x1c], cx
00586BCC 03c2                     add      eax, edx
00586BCE 5b                       pop      ebx
00586BCF 668944241a               mov      word ptr [esp + 0x1a], ax
00586BD4 8b442410                 mov      eax, dword ptr [esp + 0x10]
00586BD8 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
00586BDC 8908                     mov      dword ptr [eax], ecx
00586BDE 83c40c                   add      esp, 0xc
00586BE1 c20c00                   ret      0xc
00586BE4 90                       nop      
00586BE5 90                       nop      
00586BE6 90                       nop      
00586BE7 90                       nop      
00586BE8 90                       nop      
00586BE9 90                       nop      
00586BEA 90                       nop      
00586BEB 90                       nop      
00586BEC 90                       nop      
00586BED 90                       nop      
00586BEE 90                       nop      
00586BEF 90                       nop      
00586BF0 83ec34                   sub      esp, 0x34
00586BF3 8b4160                   mov      eax, dword ptr [ecx + 0x60]
00586BF6 894c2420                 mov      dword ptr [esp + 0x20], ecx
00586BFA 48                       dec      eax
00586BFB 0f8847020000             js       0x586e48
00586C01 53                       push     ebx
00586C02 55                       push     ebp
00586C03 8be8                     mov      ebp, eax
00586C05 56                       push     esi
00586C06 c1e504                   shl      ebp, 4
00586C09 40                       inc      eax
00586C0A 57                       push     edi
00586C0B 896c2428                 mov      dword ptr [esp + 0x28], ebp
00586C0F 8944242c                 mov      dword ptr [esp + 0x2c], eax
00586C13 eb04                     jmp      0x586c19
00586C15 8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
00586C19 036954                   add      ebp, dword ptr [ecx + 0x54]
00586C1C 896c2410                 mov      dword ptr [esp + 0x10], ebp
00586C20 8b450c                   mov      eax, dword ptr [ebp + 0xc]
00586C23 85c0                     test     eax, eax
00586C25 0f85ff010000             jne      0x586e2a
00586C2B 8a4508                   mov      al, byte ptr [ebp + 8]
00586C2E 84c0                     test     al, al
00586C30 0f85f4010000             jne      0x586e2a
00586C36 668b4500                 mov      ax, word ptr [ebp]
00586C3A 668b4d04                 mov      cx, word ptr [ebp + 4]
00586C3E 663bc1                   cmp      ax, cx
00586C41 0f85fa000000             jne      0x586d41
00586C47 668b4502                 mov      ax, word ptr [ebp + 2]
00586C4B 33c9                     xor      ecx, ecx
00586C4D 663b4506                 cmp      ax, word ptr [ebp + 6]
00586C51 8d542434                 lea      edx, [esp + 0x34]
00586C55 0f9dc1                   setge    cl
00586C58 49                       dec      ecx
00586C59 83e104                   and      ecx, 4
00586C5C 8bc1                     mov      eax, ecx
00586C5E 8bcd                     mov      ecx, ebp
00586C60 83e007                   and      eax, 7
00586C63 8d1c8588f68900           lea      ebx, [eax*4 + 0x89f688]
00586C6A 53                       push     ebx
00586C6B 52                       push     edx
00586C6C e89f68eaff               call     0x42d510
00586C71 8b10                     mov      edx, dword ptr [eax]
00586C73 663b5504                 cmp      dx, word ptr [ebp + 4]
00586C77 8954241c                 mov      dword ptr [esp + 0x1c], edx
00586C7B 668b7c241e               mov      di, word ptr [esp + 0x1e]
00586C80 750a                     jne      0x586c8c
00586C82 663b7d06                 cmp      di, word ptr [ebp + 6]
00586C86 0f849e010000             je       0x586e2a
00586C8C 0fbff7                   movsx    esi, di
00586C8F 0fbfc2                   movsx    eax, dx
00586C92 c1e609                   shl      esi, 9
00586C95 03c6                     add      eax, esi
00586C97 7814                     js       0x586cad
00586C99 3d00000400               cmp      eax, 0x40000
00586C9E 7d0d                     jge      0x586cad
00586CA0 8b0d24f98700             mov      ecx, dword ptr [0x87f924]
00586CA6 8b0481                   mov      eax, dword ptr [ecx + eax*4]
00586CA9 85c0                     test     eax, eax
00586CAB 750b                     jne      0x586cb8
00586CAD 89156871ba00             mov      dword ptr [0xba7168], edx
00586CB3 b84471ba00               mov      eax, 0xba7144
00586CB8 8b8840010000             mov      ecx, dword ptr [eax + 0x140]
00586CBE f6c501                   test     ch, 1
00586CC1 755e                     jne      0x586d21
00586CC3 b9feffffff               mov      ecx, 0xfffffffe
00586CC8 66897c2416               mov      word ptr [esp + 0x16], di
00586CCD 8d0411                   lea      eax, [ecx + edx]
00586CD0 6689442414               mov      word ptr [esp + 0x14], ax
00586CD5 0fbfc0                   movsx    eax, ax
00586CD8 03c6                     add      eax, esi
00586CDA 7815                     js       0x586cf1
00586CDC 3d00000400               cmp      eax, 0x40000
00586CE1 7d0e                     jge      0x586cf1
00586CE3 8b2d24f98700             mov      ebp, dword ptr [0x87f924]
00586CE9 8b448500                 mov      eax, dword ptr [ebp + eax*4]
00586CED 85c0                     test     eax, eax
00586CEF 750e                     jne      0x586cff
00586CF1 8b442414                 mov      eax, dword ptr [esp + 0x14]
00586CF5 a36871ba00               mov      dword ptr [0xba7168], eax
00586CFA b84471ba00               mov      eax, 0xba7144
00586CFF 8ba840010000             mov      ebp, dword ptr [eax + 0x140]
00586D05 81e5fff7ffff             and      ebp, 0xfffff7ff
00586D0B 81cd00040000             or       ebp, 0x400
00586D11 41                       inc      ecx
00586D12 83f901                   cmp      ecx, 1
00586D15 89a840010000             mov      dword ptr [eax + 0x140], ebp
00586D1B 7eb0                     jle      0x586ccd
00586D1D 8b6c2410                 mov      ebp, dword ptr [esp + 0x10]
00586D21 668b0b                   mov      cx, word ptr [ebx]
00586D24 6603ca                   add      cx, dx
00586D27 668b5302                 mov      dx, word ptr [ebx + 2]
00586D2B 6603d7                   add      dx, di
00586D2E 66894c2418               mov      word ptr [esp + 0x18], cx
00586D33 668954241a               mov      word ptr [esp + 0x1a], dx
00586D38 8b542418                 mov      edx, dword ptr [esp + 0x18]
00586D3C e932ffffff               jmp      0x586c73
00586D41 33d2                     xor      edx, edx
00586D43 663bc1                   cmp      ax, cx
00586D46 0f9dc2                   setge    dl
00586D49 4a                       dec      edx
00586D4A 8bcd                     mov      ecx, ebp
00586D4C 83e2fc                   and      edx, 0xfffffffc
00586D4F 83c206                   add      edx, 6
00586D52 8bc2                     mov      eax, edx
00586D54 83e007                   and      eax, 7
00586D57 8d1c8588f68900           lea      ebx, [eax*4 + 0x89f688]
00586D5E 8d442438                 lea      eax, [esp + 0x38]
00586D62 53                       push     ebx
00586D63 50                       push     eax
00586D64 e8a767eaff               call     0x42d510
00586D69 8b10                     mov      edx, dword ptr [eax]
00586D6B 663b5504                 cmp      dx, word ptr [ebp + 4]
00586D6F 8954243c                 mov      dword ptr [esp + 0x3c], edx
00586D73 8b74243e                 mov      esi, dword ptr [esp + 0x3e]
00586D77 750a                     jne      0x586d83
00586D79 663b7506                 cmp      si, word ptr [ebp + 6]
00586D7D 0f84a7000000             je       0x586e2a
00586D83 0fbfc6                   movsx    eax, si
00586D86 0fbffa                   movsx    edi, dx
00586D89 c1e009                   shl      eax, 9
00586D8C 03c7                     add      eax, edi
00586D8E 7814                     js       0x586da4
00586D90 3d00000400               cmp      eax, 0x40000
00586D95 7d0d                     jge      0x586da4
00586D97 8b0d24f98700             mov      ecx, dword ptr [0x87f924]
00586D9D 8b0481                   mov      eax, dword ptr [ecx + eax*4]
00586DA0 85c0                     test     eax, eax
00586DA2 750b                     jne      0x586daf
00586DA4 89156871ba00             mov      dword ptr [0xba7168], edx
00586DAA b84471ba00               mov      eax, 0xba7144
00586DAF 8b8840010000             mov      ecx, dword ptr [eax + 0x140]
00586DB5 f6c501                   test     ch, 1
00586DB8 7550                     jne      0x586e0a
00586DBA b9feffffff               mov      ecx, 0xfffffffe
00586DBF 6689542420               mov      word ptr [esp + 0x20], dx
00586DC4 8d040e                   lea      eax, [esi + ecx]
00586DC7 6689442422               mov      word ptr [esp + 0x22], ax
00586DCC 0fbfc0                   movsx    eax, ax
00586DCF c1e009                   shl      eax, 9
00586DD2 03c7                     add      eax, edi
00586DD4 7819                     js       0x586def
00586DD6 3d00000400               cmp      eax, 0x40000
00586DDB 7d12                     jge      0x586def
00586DDD 8b2d24f98700             mov      ebp, dword ptr [0x87f924]
00586DE3 8b448500                 mov      eax, dword ptr [ebp + eax*4]
00586DE7 8b6c2410                 mov      ebp, dword ptr [esp + 0x10]
00586DEB 85c0                     test     eax, eax
00586DED 750e                     jne      0x586dfd
00586DEF 8b442420                 mov      eax, dword ptr [esp + 0x20]
00586DF3 a36871ba00               mov      dword ptr [0xba7168], eax
00586DF8 b84471ba00               mov      eax, 0xba7144
00586DFD 8088410100000c           or       byte ptr [eax + 0x141], 0xc
00586E04 41                       inc      ecx
00586E05 83f901                   cmp      ecx, 1
00586E08 7eba                     jle      0x586dc4
00586E0A 668b0b                   mov      cx, word ptr [ebx]
00586E0D 6603ca                   add      cx, dx
00586E10 668b5302                 mov      dx, word ptr [ebx + 2]
00586E14 6603d6                   add      dx, si
00586E17 66894c2424               mov      word ptr [esp + 0x24], cx
00586E1C 6689542426               mov      word ptr [esp + 0x26], dx
00586E21 8b542424                 mov      edx, dword ptr [esp + 0x24]
00586E25 e941ffffff               jmp      0x586d6b
00586E2A 8b6c2428                 mov      ebp, dword ptr [esp + 0x28]
00586E2E 8b44242c                 mov      eax, dword ptr [esp + 0x2c]
00586E32 83ed10                   sub      ebp, 0x10
00586E35 48                       dec      eax
00586E36 896c2428                 mov      dword ptr [esp + 0x28], ebp
00586E3A 8944242c                 mov      dword ptr [esp + 0x2c], eax
00586E3E 0f85d1fdffff             jne      0x586c15
00586E44 5f                       pop      edi
00586E45 5e                       pop      esi
00586E46 5d                       pop      ebp
00586E47 5b                       pop      ebx
00586E48 83c434                   add      esp, 0x34
00586E4B c3                       ret      
00586E4C 90                       nop      
00586E4D 90                       nop      
00586E4E 90                       nop      
00586E4F 90                       nop      
00586E50 8b442408                 mov      eax, dword ptr [esp + 8]
00586E54 53                       push     ebx
00586E55 55                       push     ebp
00586E56 56                       push     esi
00586E57 0fbf30                   movsx    esi, word ptr [eax]
00586E5A 8bd9                     mov      ebx, ecx
00586E5C 57                       push     edi
00586E5D 0fbf7802                 movsx    edi, word ptr [eax + 2]
00586E61 8b9304010000             mov      edx, dword ptr [ebx + 0x104]
00586E67 8b83fc000000             mov      eax, dword ptr [ebx + 0xfc]
00586E6D 8b8bf4000000             mov      ecx, dword ptr [ebx + 0xf4]
00586E73 03d0                     add      edx, eax
00586E75 d1e2                     shl      edx, 1
00586E77 8bee                     mov      ebp, esi
00586E79 2bd1                     sub      edx, ecx
00586E7B 2bef                     sub      ebp, edi
00586E7D 3bea                     cmp      ebp, edx
00586E7F 7c24                     jl       0x586ea5
00586E81 ba01000000               mov      edx, 1
00586E86 2bd0                     sub      edx, eax
00586E88 8b8304010000             mov      eax, dword ptr [ebx + 0x104]
00586E8E 2bd0                     sub      edx, eax
00586E90 d1e2                     shl      edx, 1
00586E92 8bc2                     mov      eax, edx
00586E94 2bc7                     sub      eax, edi
00586E96 03c1                     add      eax, ecx
00586E98 03c6                     add      eax, esi
00586E9A 99                       cdq      
00586E9B 2bc2                     sub      eax, edx
00586E9D d1f8                     sar      eax, 1
00586E9F 2bf0                     sub      esi, eax
00586EA1 03f8                     add      edi, eax
00586EA3 eb22                     jmp      0x586ec7
00586EA5 8d1400                   lea      edx, [eax + eax]
00586EA8 8be9                     mov      ebp, ecx
00586EAA 2bea                     sub      ebp, edx
00586EAC 8bd7                     mov      edx, edi
00586EAE 2bd6                     sub      edx, esi
00586EB0 3bd5                     cmp      edx, ebp
00586EB2 7c13                     jl       0x586ec7
00586EB4 8d440002                 lea      eax, [eax + eax + 2]
00586EB8 2bc1                     sub      eax, ecx
00586EBA 2bc6                     sub      eax, esi
00586EBC 03c7                     add      eax, edi
00586EBE 99                       cdq      
00586EBF 2bc2                     sub      eax, edx
00586EC1 d1f8                     sar      eax, 1
00586EC3 2bf8                     sub      edi, eax
00586EC5 03f0                     add      esi, eax
00586EC7 0fbfc7                   movsx    eax, di
00586ECA 0fbfce                   movsx    ecx, si
00586ECD c1e009                   shl      eax, 9
00586ED0 03c1                     add      eax, ecx
00586ED2 6689742418               mov      word ptr [esp + 0x18], si
00586ED7 66897c241a               mov      word ptr [esp + 0x1a], di
00586EDC 7818                     js       0x586ef6
00586EDE 3d00000400               cmp      eax, 0x40000
00586EE3 7d11                     jge      0x586ef6
00586EE5 8b1524f98700             mov      edx, dword ptr [0x87f924]
00586EEB 8b0482                   mov      eax, dword ptr [edx + eax*4]
00586EEE 85c0                     test     eax, eax
00586EF0 7404                     je       0x586ef6
00586EF2 8bc8                     mov      ecx, eax
00586EF4 eb0e                     jmp      0x586f04
00586EF6 8b442418                 mov      eax, dword ptr [esp + 0x18]
00586EFA b94471ba00               mov      ecx, 0xba7144
00586EFF a36871ba00               mov      dword ptr [0xba7168], eax
00586F04 8a911c010000             mov      dl, byte ptr [ecx + 0x11c]
00586F0A 0fbe811b010000           movsx    eax, byte ptr [ecx + 0x11b]
00586F11 84d2                     test     dl, dl
00586F13 741a                     je       0x586f2f
00586F15 8b8b00010000             mov      ecx, dword ptr [ebx + 0x100]
00586F1B 8b93f4000000             mov      edx, dword ptr [ebx + 0xf4]
00586F21 8d4c4a04                 lea      ecx, [edx + ecx*2 + 4]
00586F25 8d1437                   lea      edx, [edi + esi]
00586F28 03c8                     add      ecx, eax
00586F2A 3bd1                     cmp      edx, ecx
00586F2C 7d01                     jge      0x586f2f
00586F2E 40                       inc      eax
00586F2F 8b8b00010000             mov      ecx, dword ptr [ebx + 0x100]
00586F35 8babf4000000             mov      ebp, dword ptr [ebx + 0xf4]
00586F3B 8d1437                   lea      edx, [edi + esi]
00586F3E 8d6c4d00                 lea      ebp, [ebp + ecx*2]
00586F42 03e8                     add      ebp, eax
00586F44 3bd5                     cmp      edx, ebp
00586F46 7f20                     jg       0x586f68
00586F48 46                       inc      esi
00586F49 8d442418                 lea      eax, [esp + 0x18]
00586F4D 47                       inc      edi
00586F4E 6a01                     push     1
00586F50 50                       push     eax
00586F51 8bcb                     mov      ecx, ebx
00586F53 6689742420               mov      word ptr [esp + 0x20], si
00586F58 66897c2422               mov      word ptr [esp + 0x22], di
00586F5D e8fe14ffff               call     0x578460
00586F62 84c0                     test     al, al
00586F64 74e2                     je       0x586f48
00586F66 eb36                     jmp      0x586f9e
00586F68 8bab08010000             mov      ebp, dword ptr [ebx + 0x108]
00586F6E 03e9                     add      ebp, ecx
00586F70 8b8bf4000000             mov      ecx, dword ptr [ebx + 0xf4]
00586F76 8d4c6902                 lea      ecx, [ecx + ebp*2 + 2]
00586F7A 03c8                     add      ecx, eax
00586F7C 3bd1                     cmp      edx, ecx
00586F7E 7e1e                     jle      0x586f9e
00586F80 4e                       dec      esi
00586F81 8d542418                 lea      edx, [esp + 0x18]
00586F85 4f                       dec      edi
00586F86 6a01                     push     1
00586F88 52                       push     edx
00586F89 8bcb                     mov      ecx, ebx
00586F8B 6689742420               mov      word ptr [esp + 0x20], si
00586F90 66897c2422               mov      word ptr [esp + 0x22], di
00586F95 e8c614ffff               call     0x578460
00586F9A 84c0                     test     al, al
00586F9C 74e2                     je       0x586f80
00586F9E 8b442414                 mov      eax, dword ptr [esp + 0x14]
00586FA2 66897c241a               mov      word ptr [esp + 0x1a], di
00586FA7 6689742418               mov      word ptr [esp + 0x18], si
00586FAC 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
00586FB0 5f                       pop      edi
00586FB1 5e                       pop      esi
00586FB2 5d                       pop      ebp
00586FB3 8908                     mov      dword ptr [eax], ecx
00586FB5 5b                       pop      ebx
00586FB6 c20800                   ret      8
00586FB9 90                       nop      
00586FBA 90                       nop      
00586FBB 90                       nop      
00586FBC 90                       nop      
00586FBD 90                       nop      
00586FBE 90                       nop      
00586FBF 90                       nop      
00586FC0 55                       push     ebp
00586FC1 8bec                     mov      ebp, esp
00586FC3 83e4f8                   and      esp, 0xfffffff8
00586FC6 83ec34                   sub      esp, 0x34
00586FC9 a180d4ab00               mov      eax, dword ptr [0xabd480]
00586FCE 53                       push     ebx
00586FCF 56                       push     esi
00586FD0 57                       push     edi
00586FD1 8b7d0c                   mov      edi, dword ptr [ebp + 0xc]
00586FD4 89442420                 mov      dword ptr [esp + 0x20], eax
00586FD8 894c2428                 mov      dword ptr [esp + 0x28], ecx
00586FDC c744243800000000         mov      dword ptr [esp + 0x38], 0
00586FE4 0fbf4702                 movsx    eax, word ptr [edi + 2]
00586FE8 0fbf0f                   movsx    ecx, word ptr [edi]
00586FEB c1e009                   shl      eax, 9
00586FEE 03c1                     add      eax, ecx
00586FF0 c744243c0088c340         mov      dword ptr [esp + 0x3c], 0x40c38800
00586FF8 7818                     js       0x587012
00586FFA 3d00000400               cmp      eax, 0x40000
00586FFF 7d11                     jge      0x587012
00587001 8b1524f98700             mov      edx, dword ptr [0x87f924]
00587007 8b0482                   mov      eax, dword ptr [edx + eax*4]
0058700A 85c0                     test     eax, eax
0058700C 7404                     je       0x587012
0058700E 8bd8                     mov      ebx, eax
00587010 eb0c                     jmp      0x58701e
00587012 8b07                     mov      eax, dword ptr [edi]
00587014 bb4471ba00               mov      ebx, 0xba7144
00587019 a36871ba00               mov      dword ptr [0xba7168], eax
0058701E 8b4338                   mov      eax, dword ptr [ebx + 0x38]
00587021 85c0                     test     eax, eax
00587023 7d10                     jge      0x587035
00587025 8b4508                   mov      eax, dword ptr [ebp + 8]
00587028 8b0f                     mov      ecx, dword ptr [edi]
0058702A 8908                     mov      dword ptr [eax], ecx
0058702C 5f                       pop      edi
0058702D 5e                       pop      esi
0058702E 5b                       pop      ebx
0058702F 8be5                     mov      esp, ebp
00587031 5d                       pop      ebp
00587032 c20c00                   ret      0xc
00587035 8b152ceda800             mov      edx, dword ptr [0xa8ed2c]
0058703B 8b3482                   mov      esi, dword ptr [edx + eax*4]
0058703E 8bce                     mov      ecx, esi
00587040 8b06                     mov      eax, dword ptr [esi]
00587042 ff909c000000             call     dword ptr [eax + 0x9c]
00587048 8b8ee4020000             mov      ecx, dword ptr [esi + 0x2e4]
0058704E 8b96e8020000             mov      edx, dword ptr [esi + 0x2e8]
00587054 894c2414                 mov      dword ptr [esp + 0x14], ecx
00587058 33c9                     xor      ecx, ecx
0058705A 8a8b1a010000             mov      cl, byte ptr [ebx + 0x11a]
00587060 89442424                 mov      dword ptr [esp + 0x24], eax
00587064 8bc1                     mov      eax, ecx
00587066 8954241c                 mov      dword ptr [esp + 0x1c], edx
0058706A 99                       cdq      
0058706B f77c2414                 idiv     dword ptr [esp + 0x14]
0058706F 8bc1                     mov      eax, ecx
00587071 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
00587075 668bda                   mov      bx, dx
00587078 99                       cdq      
00587079 f7f9                     idiv     ecx
0058707B 668b17                   mov      dx, word ptr [edi]
0058707E 662bd3                   sub      dx, bx
00587081 33db                     xor      ebx, ebx
00587083 6689542430               mov      word ptr [esp + 0x30], dx
00587088 668b5702                 mov      dx, word ptr [edi + 2]
0058708C 662bd0                   sub      dx, ax
0058708F 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
00587093 85c0                     test     eax, eax
00587095 6689542432               mov      word ptr [esp + 0x32], dx
0058709A 0f8ec4000000             jle      0x587164
005870A0 33ff                     xor      edi, edi
005870A2 85c9                     test     ecx, ecx
005870A4 0f8ead000000             jle      0x587157
005870AA 8b442432                 mov      eax, dword ptr [esp + 0x32]
005870AE 8d0c03                   lea      ecx, [ebx + eax]
005870B1 66894c241a               mov      word ptr [esp + 0x1a], cx
005870B6 8b542430                 mov      edx, dword ptr [esp + 0x30]
005870BA 8d0417                   lea      eax, [edi + edx]
005870BD 8b96e4020000             mov      edx, dword ptr [esi + 0x2e4]
005870C3 0fafd3                   imul     edx, ebx
005870C6 6689442418               mov      word ptr [esp + 0x18], ax
005870CB 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
005870CF 8b442424                 mov      eax, dword ptr [esp + 0x24]
005870D3 03d7                     add      edx, edi
005870D5 894c2410                 mov      dword ptr [esp + 0x10], ecx
005870D9 8b4c9010                 mov      ecx, dword ptr [eax + edx*4 + 0x10]
005870DD 85c9                     test     ecx, ecx
005870DF 7469                     je       0x58714a
005870E1 8d4c2410                 lea      ecx, [esp + 0x10]
005870E5 6a01                     push     1
005870E7 51                       push     ecx
005870E8 8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
005870EC e86f13ffff               call     0x578460
005870F1 84c0                     test     al, al
005870F3 7455                     je       0x58714a
005870F5 8b4d10                   mov      ecx, dword ptr [ebp + 0x10]
005870F8 83ec08                   sub      esp, 8
005870FB 0fbf442418               movsx    eax, word ptr [esp + 0x18]
00587100 0fbf11                   movsx    edx, word ptr [ecx]
00587103 2bc2                     sub      eax, edx
00587105 0fbf5102                 movsx    edx, word ptr [ecx + 2]
00587109 0fbf4c241a               movsx    ecx, word ptr [esp + 0x1a]
0058710E 2bca                     sub      ecx, edx
00587110 8bd1                     mov      edx, ecx
00587112 0fafd1                   imul     edx, ecx
00587115 8bc8                     mov      ecx, eax
00587117 0fafc8                   imul     ecx, eax
0058711A 03d1                     add      edx, ecx
0058711C 89542434                 mov      dword ptr [esp + 0x34], edx
00587120 db442434                 fild     dword ptr [esp + 0x34]
00587124 dd1c24                   fstp     qword ptr [esp]
00587127 e8143bf4ff               call     0x4cac40
0058712C dc542440                 fcom     qword ptr [esp + 0x40]
00587130 83c408                   add      esp, 8
00587133 dfe0                     fnstsw   ax
00587135 f6c401                   test     ah, 1
00587138 740e                     je       0x587148
0058713A 8b542410                 mov      edx, dword ptr [esp + 0x10]
0058713E dd5c2438                 fstp     qword ptr [esp + 0x38]
00587142 89542420                 mov      dword ptr [esp + 0x20], edx
00587146 eb02                     jmp      0x58714a
00587148 ddd8                     fstp     st(0)
0058714A 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0058714E 47                       inc      edi
0058714F 3bf9                     cmp      edi, ecx
00587151 0f8c5fffffff             jl       0x5870b6
00587157 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0058715B 43                       inc      ebx
0058715C 3bd8                     cmp      ebx, eax
0058715E 0f8c3cffffff             jl       0x5870a0
00587164 8b4508                   mov      eax, dword ptr [ebp + 8]
00587167 8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
0058716B 5f                       pop      edi
0058716C 5e                       pop      esi
0058716D 8908                     mov      dword ptr [eax], ecx
0058716F 5b                       pop      ebx
00587170 8be5                     mov      esp, ebp
00587172 5d                       pop      ebp
00587173 c20c00                   ret      0xc
00587176 90                       nop      
00587177 90                       nop      
00587178 90                       nop      
00587179 90                       nop      
0058717A 90                       nop      
0058717B 90                       nop      
0058717C 90                       nop      
0058717D 90                       nop      
0058717E 90                       nop      
0058717F 90                       nop      
00587180 83ec1c                   sub      esp, 0x1c
00587183 53                       push     ebx
00587184 55                       push     ebp
00587185 8be9                     mov      ebp, ecx
00587187 56                       push     esi
00587188 57                       push     edi
00587189 896c2414                 mov      dword ptr [esp + 0x14], ebp
0058718D 8b85d4000000             mov      eax, dword ptr [ebp + 0xd4]
00587193 8d8dd4000000             lea      ecx, [ebp + 0xd4]
00587199 c644241300               mov      byte ptr [esp + 0x13], 0
0058719E 894c2428                 mov      dword ptr [esp + 0x28], ecx
005871A2 ff500c                   call     dword ptr [eax + 0xc]
005871A5 8b5c2430                 mov      ebx, dword ptr [esp + 0x30]
005871A9 0fbf4302                 movsx    eax, word ptr [ebx + 2]
005871AD 0fbf0b                   movsx    ecx, word ptr [ebx]
005871B0 c1e009                   shl      eax, 9
005871B3 03c1                     add      eax, ecx
005871B5 7818                     js       0x5871cf
005871B7 3d00000400               cmp      eax, 0x40000
005871BC 7d11                     jge      0x5871cf
005871BE 8b1524f98700             mov      edx, dword ptr [0x87f924]
005871C4 8b0482                   mov      eax, dword ptr [edx + eax*4]
005871C7 85c0                     test     eax, eax
005871C9 7404                     je       0x5871cf
005871CB 8bf8                     mov      edi, eax
005871CD eb0c                     jmp      0x5871db
005871CF 8b03                     mov      eax, dword ptr [ebx]
005871D1 bf4471ba00               mov      edi, 0xba7144
005871D6 a36871ba00               mov      dword ptr [0xba7168], eax
005871DB 8b4744                   mov      eax, dword ptr [edi + 0x44]
005871DE 83f84a                   cmp      eax, 0x4a
005871E1 7c16                     jl       0x5871f9
005871E3 83f863                   cmp      eax, 0x63
005871E6 7f11                     jg       0x5871f9
005871E8 53                       push     ebx
005871E9 8bcd                     mov      ecx, ebp
005871EB e8b048ffff               call     0x57baa0
005871F0 88442413                 mov      byte ptr [esp + 0x13], al
005871F4 e98f010000               jmp      0x587388
005871F9 3dcd000000               cmp      eax, 0xcd
005871FE 7c18                     jl       0x587218
00587200 3de6000000               cmp      eax, 0xe6
00587205 7f11                     jg       0x587218
00587207 53                       push     ebx
00587208 8bcd                     mov      ecx, ebp
0058720A e8e15affff               call     0x57ccf0
0058720F 88442413                 mov      byte ptr [esp + 0x13], al
00587213 e970010000               jmp      0x587388
00587218 8b4738                   mov      eax, dword ptr [edi + 0x38]
0058721B 8b15280eaa00             mov      edx, dword ptr [0xaa0e28]
00587221 2bc2                     sub      eax, edx
00587223 8b9740010000             mov      edx, dword ptr [edi + 0x140]
00587229 40                       inc      eax
0058722A 33c9                     xor      ecx, ecx
0058722C f6c601                   test     dh, 1
0058722F 0f8484000000             je       0x5872b9
00587235 f6c280                   test     dl, 0x80
00587238 742d                     je       0x587267
0058723A 8b5724                   mov      edx, dword ptr [edi + 0x24]
0058723D 89542418                 mov      dword ptr [esp + 0x18], edx
00587241 0fbf4c241a               movsx    ecx, word ptr [esp + 0x1a]
00587246 0fbff2                   movsx    esi, dx
00587249 c1e109                   shl      ecx, 9
0058724C 03ce                     add      ecx, esi
0058724E 7845                     js       0x587295
00587250 81f900000400             cmp      ecx, 0x40000
00587256 7d3d                     jge      0x587295
00587258 8b3524f98700             mov      esi, dword ptr [0x87f924]
0058725E 8b0c8e                   mov      ecx, dword ptr [esi + ecx*4]
00587261 85c9                     test     ecx, ecx
00587263 753f                     jne      0x5872a4
00587265 eb2e                     jmp      0x587295
00587267 8b4f2c                   mov      ecx, dword ptr [edi + 0x2c]
0058726A 8b5124                   mov      edx, dword ptr [ecx + 0x24]
0058726D 89542418                 mov      dword ptr [esp + 0x18], edx
00587271 0fbf4c241a               movsx    ecx, word ptr [esp + 0x1a]
00587276 0fbff2                   movsx    esi, dx
00587279 c1e109                   shl      ecx, 9
0058727C 03ce                     add      ecx, esi
0058727E 7815                     js       0x587295
00587280 81f900000400             cmp      ecx, 0x40000
00587286 7d0d                     jge      0x587295
00587288 8b3524f98700             mov      esi, dword ptr [0x87f924]
0058728E 8b0c8e                   mov      ecx, dword ptr [esi + ecx*4]
00587291 85c9                     test     ecx, ecx
00587293 750f                     jne      0x5872a4
00587295 b94471ba00               mov      ecx, 0xba7144
0058729A 89156871ba00             mov      dword ptr [0xba7168], edx
005872A0 85c9                     test     ecx, ecx
005872A2 7415                     je       0x5872b9
005872A4 8b5144                   mov      edx, dword ptr [ecx + 0x44]
005872A7 83fa18                   cmp      edx, 0x18
005872AA 0f844e010000             je       0x5873fe
005872B0 83fa19                   cmp      edx, 0x19
005872B3 0f8445010000             je       0x5873fe
005872B9 8b3530adab00             mov      esi, dword ptr [0xabad30]
005872BF 3bc6                     cmp      eax, esi
005872C1 0f8437010000             je       0x5873fe
005872C7 8d5601                   lea      edx, [esi + 1]
005872CA 3bc2                     cmp      eax, edx
005872CC 89542418                 mov      dword ptr [esp + 0x18], edx
005872D0 0f8428010000             je       0x5873fe
005872D6 8d5602                   lea      edx, [esi + 2]
005872D9 3bc2                     cmp      eax, edx
005872DB 8954241c                 mov      dword ptr [esp + 0x1c], edx
005872DF 0f8419010000             je       0x5873fe
005872E5 8d5603                   lea      edx, [esi + 3]
005872E8 3bc2                     cmp      eax, edx
005872EA 89542420                 mov      dword ptr [esp + 0x20], edx
005872EE 0f840a010000             je       0x5873fe
005872F4 8b152810aa00             mov      edx, dword ptr [0xaa1028]
005872FA 3bc2                     cmp      eax, edx
005872FC 0f84fc000000             je       0x5873fe
00587302 8d5a01                   lea      ebx, [edx + 1]
00587305 3bc3                     cmp      eax, ebx
00587307 895c2424                 mov      dword ptr [esp + 0x24], ebx
0058730B 0f84e9000000             je       0x5873fa
00587311 8d5a02                   lea      ebx, [edx + 2]
00587314 3bc3                     cmp      eax, ebx
00587316 0f84de000000             je       0x5873fa
0058731C 8d6a03                   lea      ebp, [edx + 3]
0058731F 3bc5                     cmp      eax, ebp
00587321 0f84cf000000             je       0x5873f6
00587327 8b4738                   mov      eax, dword ptr [edi + 0x38]
0058732A 8b3d1cadab00             mov      edi, dword ptr [0xabad1c]
00587330 2bc7                     sub      eax, edi
00587332 40                       inc      eax
00587333 85c9                     test     ecx, ecx
00587335 7413                     je       0x58734a
00587337 8b4944                   mov      ecx, dword ptr [ecx + 0x44]
0058733A 81f9ed000000             cmp      ecx, 0xed
00587340 7430                     je       0x587372
00587342 81f9ee000000             cmp      ecx, 0xee
00587348 7428                     je       0x587372
0058734A 3bc6                     cmp      eax, esi
0058734C 7424                     je       0x587372
0058734E 3b442418                 cmp      eax, dword ptr [esp + 0x18]
00587352 741e                     je       0x587372
00587354 3b44241c                 cmp      eax, dword ptr [esp + 0x1c]
00587358 7418                     je       0x587372
0058735A 3b442420                 cmp      eax, dword ptr [esp + 0x20]
0058735E 7412                     je       0x587372
00587360 3bc2                     cmp      eax, edx
00587362 740e                     je       0x587372
00587364 3b442424                 cmp      eax, dword ptr [esp + 0x24]
00587368 7408                     je       0x587372
0058736A 3bc3                     cmp      eax, ebx
0058736C 7404                     je       0x587372
0058736E 3bc5                     cmp      eax, ebp
00587370 7512                     jne      0x587384
00587372 8b542430                 mov      edx, dword ptr [esp + 0x30]
00587376 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0058737A 52                       push     edx
0058737B e810a1feff               call     0x571490
00587380 88442413                 mov      byte ptr [esp + 0x13], al
00587384 8b6c2414                 mov      ebp, dword ptr [esp + 0x14]
00587388 8b85e4000000             mov      eax, dword ptr [ebp + 0xe4]
0058738E 33f6                     xor      esi, esi
00587390 85c0                     test     eax, eax
00587392 7e4b                     jle      0x5873df
00587394 8b85d8000000             mov      eax, dword ptr [ebp + 0xd8]
0058739A 0fbf14b0                 movsx    edx, word ptr [eax + esi*4]
0058739E 8d0cb0                   lea      ecx, [eax + esi*4]
005873A1 0fbf44b002               movsx    eax, word ptr [eax + esi*4 + 2]
005873A6 c1e009                   shl      eax, 9
005873A9 03c2                     add      eax, edx
005873AB 7814                     js       0x5873c1
005873AD 3d00000400               cmp      eax, 0x40000
005873B2 7d0d                     jge      0x5873c1
005873B4 8b1524f98700             mov      edx, dword ptr [0x87f924]
005873BA 8b0482                   mov      eax, dword ptr [edx + eax*4]
005873BD 85c0                     test     eax, eax
005873BF 750c                     jne      0x5873cd
005873C1 8b01                     mov      eax, dword ptr [ecx]
005873C3 a36871ba00               mov      dword ptr [0xba7168], eax
005873C8 b84471ba00               mov      eax, 0xba7144
005873CD 8bc8                     mov      ecx, eax
005873CF e84c03f0ff               call     0x487720
005873D4 8b85e4000000             mov      eax, dword ptr [ebp + 0xe4]
005873DA 46                       inc      esi
005873DB 3bf0                     cmp      esi, eax
005873DD 7cb5                     jl       0x587394
005873DF 8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
005873E3 8b11                     mov      edx, dword ptr [ecx]
005873E5 ff520c                   call     dword ptr [edx + 0xc]
005873E8 8a442413                 mov      al, byte ptr [esp + 0x13]
005873EC 5f                       pop      edi
005873ED 5e                       pop      esi
005873EE 5d                       pop      ebp
005873EF 5b                       pop      ebx
005873F0 83c41c                   add      esp, 0x1c
005873F3 c20400                   ret      4
005873F6 8b6c2414                 mov      ebp, dword ptr [esp + 0x14]
005873FA 8b5c2430                 mov      ebx, dword ptr [esp + 0x30]
005873FE 53                       push     ebx
005873FF 8bcd                     mov      ecx, ebp
00587401 e89af7feff               call     0x576ba0
00587406 88442413                 mov      byte ptr [esp + 0x13], al
0058740A e979ffffff               jmp      0x587388
0058740F 90                       nop      
00587410 83ec30                   sub      esp, 0x30
00587413 53                       push     ebx
00587414 55                       push     ebp
00587415 56                       push     esi
00587416 8b742440                 mov      esi, dword ptr [esp + 0x40]
0058741A 57                       push     edi
0058741B 894c243c                 mov      dword ptr [esp + 0x3c], ecx
0058741F c644241200               mov      byte ptr [esp + 0x12], 0
00587424 c644241300               mov      byte ptr [esp + 0x13], 0
00587429 33db                     xor      ebx, ebx
0058742B c7442414ffffffff         mov      dword ptr [esp + 0x14], 0xffffffff
00587433 bdfeffffff               mov      ebp, 0xfffffffe
00587438 bffeffffff               mov      edi, 0xfffffffe
0058743D 668bc5                   mov      ax, bp
00587440 668bcf                   mov      cx, di
00587443 66034602                 add      ax, word ptr [esi + 2]
00587447 66030e                   add      cx, word ptr [esi]
0058744A 6689442446               mov      word ptr [esp + 0x46], ax
0058744F 66894c2444               mov      word ptr [esp + 0x44], cx
00587454 0fbfc0                   movsx    eax, ax
00587457 0fbfc9                   movsx    ecx, cx
0058745A c1e009                   shl      eax, 9
0058745D 03c1                     add      eax, ecx
0058745F 7814                     js       0x587475
00587461 3d00000400               cmp      eax, 0x40000
00587466 7d0d                     jge      0x587475
00587468 8b1524f98700             mov      edx, dword ptr [0x87f924]
0058746E 8b0482                   mov      eax, dword ptr [edx + eax*4]
00587471 85c0                     test     eax, eax
00587473 750e                     jne      0x587483
00587475 8b442444                 mov      eax, dword ptr [esp + 0x44]
00587479 a36871ba00               mov      dword ptr [0xba7168], eax
0058747E b84471ba00               mov      eax, 0xba7144
00587483 8b5038                   mov      edx, dword ptr [eax + 0x38]
00587486 a11cadab00               mov      eax, dword ptr [0xabad1c]
0058748B 3bd0                     cmp      edx, eax
0058748D 7c74                     jl       0x587503
0058748F 83c010                   add      eax, 0x10
00587492 3bd0                     cmp      edx, eax
00587494 7d6d                     jge      0x587503
00587496 668bc5                   mov      ax, bp
00587499 668bcf                   mov      cx, di
0058749C 66034602                 add      ax, word ptr [esi + 2]
