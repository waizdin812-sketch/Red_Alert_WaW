00586780  83ec08                   sub      esp, 8
00586783  894c2404                 mov      dword ptr [esp + 4], ecx
00586787  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0058678B  83f9ff                   cmp      ecx, -1
0058678E  740d                     je       0x58679d
00586790  b801000000               mov      eax, 1
00586795  d3e0                     shl      eax, cl
00586797  89442400                 mov      dword ptr [esp], eax
0058679B  eb08                     jmp      0x5867a5
0058679D  c744240000000000         mov      dword ptr [esp], 0
005867A5  53                       push     ebx
005867A6  8b5c2410                 mov      ebx, dword ptr [esp + 0x10]
005867AA  55                       push     ebp
005867AB  56                       push     esi
005867AC  8b03                     mov      eax, dword ptr [ebx]
005867AE  8b7308                   mov      esi, dword ptr [ebx + 8]
005867B1  8bc8                     mov      ecx, eax
005867B3  57                       push     edi
005867B4  03ce                     add      ecx, esi
005867B6  8944241c                 mov      dword ptr [esp + 0x1c], eax
005867BA  3bc1                     cmp      eax, ecx
005867BC  0f8db2000000             jge      0x586874
005867C2  8b7b04                   mov      edi, dword ptr [ebx + 4]
005867C5  8b730c                   mov      esi, dword ptr [ebx + 0xc]
005867C8  8bd7                     mov      edx, edi
005867CA  03d6                     add      edx, esi
005867CC  3bfa                     cmp      edi, edx
005867CE  0f8d8c000000             jge      0x586860
005867D4  6689442420               mov      word ptr [esp + 0x20], ax
005867D9  0fbfe8                   movsx    ebp, ax
005867DC  0fbfc7                   movsx    eax, di
005867DF  c1e009                   shl      eax, 9
005867E2  03c5                     add      eax, ebp
005867E4  66897c2422               mov      word ptr [esp + 0x22], di
005867E9  7818                     js       0x586803
005867EB  3d00000400               cmp      eax, 0x40000
005867F0  7d11                     jge      0x586803
005867F2  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
005867F8  8b0481                   mov      eax, dword ptr [ecx + eax*4]
005867FB  85c0                     test     eax, eax
005867FD  7404                     je       0x586803
005867FF  8bf0                     mov      esi, eax
00586801  eb0f                     jmp      0x586812
00586803  8b542420                 mov      edx, dword ptr [esp + 0x20]
00586807  be4471ba00               mov      esi, 0xba7144
0058680C  89156871ba00             mov      dword ptr [0xba7168], edx
00586812  6a00                     push     0
00586814  8bce                     mov      ecx, esi
00586816  e8355defff               call     0x47c550
0058681B  85c0                     test     eax, eax
0058681D  756b                     jne      0x58688a
0058681F  8b442410                 mov      eax, dword ptr [esp + 0x10]
00586823  8b8edc000000             mov      ecx, dword ptr [esi + 0xdc]
00586829  85c8                     test     eax, ecx
0058682B  755d                     jne      0x58688a
0058682D  837e44ff                 cmp      dword ptr [esi + 0x44], -1
00586831  7557                     jne      0x58688a
00586833  8b464c                   mov      eax, dword ptr [esi + 0x4c]
00586836  85c0                     test     eax, eax
00586838  7550                     jne      0x58688a
0058683A  8a861c010000             mov      al, byte ptr [esi + 0x11c]
00586840  84c0                     test     al, al
00586842  7546                     jne      0x58688a
00586844  8bce                     mov      ecx, esi
00586846  e8d55cefff               call     0x47c520
0058684B  85c0                     test     eax, eax
0058684D  753b                     jne      0x58688a
0058684F  8b4b04                   mov      ecx, dword ptr [ebx + 4]
00586852  8b530c                   mov      edx, dword ptr [ebx + 0xc]
00586855  47                       inc      edi
00586856  03ca                     add      ecx, edx
00586858  3bf9                     cmp      edi, ecx
0058685A  7c80                     jl       0x5867dc
0058685C  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
00586860  8b13                     mov      edx, dword ptr [ebx]
00586862  8b7308                   mov      esi, dword ptr [ebx + 8]
00586865  40                       inc      eax
00586866  03d6                     add      edx, esi
00586868  3bc2                     cmp      eax, edx
0058686A  8944241c                 mov      dword ptr [esp + 0x1c], eax
0058686E  0f8c4effffff             jl       0x5867c2
00586874  8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
00586878  6a01                     push     1
0058687A  53                       push     ebx
0058687B  e8101bffff               call     0x578390
00586880  5f                       pop      edi
00586881  5e                       pop      esi
00586882  5d                       pop      ebp
00586883  5b                       pop      ebx
00586884  83c408                   add      esp, 8
00586887  c20800                   ret      8
0058688A  5f                       pop      edi
0058688B  5e                       pop      esi
0058688C  5d                       pop      ebp
0058688D  32c0                     xor      al, al
0058688F  5b                       pop      ebx
00586890  83c408                   add      esp, 8
00586893  c20800                   ret      8
00586896  90                       nop      
00586897  90                       nop      
00586898  90                       nop      
00586899  90                       nop      
0058689A  90                       nop      
0058689B  90                       nop      
0058689C  90                       nop      
0058689D  90                       nop      
0058689E  90                       nop      
0058689F  90                       nop      
005868A0  83ec18                   sub      esp, 0x18
005868A3  53                       push     ebx
005868A4  55                       push     ebp
005868A5  56                       push     esi
005868A6  8b742428                 mov      esi, dword ptr [esp + 0x28]
005868AA  8be9                     mov      ebp, ecx
005868AC  33c0                     xor      eax, eax
005868AE  8b1e                     mov      ebx, dword ptr [esi]
005868B0  8b5608                   mov      edx, dword ptr [esi + 8]
005868B3  03d3                     add      edx, ebx
005868B5  b90a000000               mov      ecx, 0xa
005868BA  3bda                     cmp      ebx, edx
005868BC  89442410                 mov      dword ptr [esp + 0x10], eax
005868C0  89442414                 mov      dword ptr [esp + 0x14], eax
005868C4  c644241801               mov      byte ptr [esp + 0x18], 1
005868C9  88442419                 mov      byte ptr [esp + 0x19], al
005868CD  c744240c90387e00         mov      dword ptr [esp + 0xc], 0x7e3890
005868D5  894c2420                 mov      dword ptr [esp + 0x20], ecx
005868D9  8944241c                 mov      dword ptr [esp + 0x1c], eax
005868DD  7d7b                     jge      0x58695a
005868DF  57                       push     edi
005868E0  8b7e04                   mov      edi, dword ptr [esi + 4]
005868E3  8b560c                   mov      edx, dword ptr [esi + 0xc]
005868E6  03d7                     add      edx, edi
005868E8  3bfa                     cmp      edi, edx
005868EA  7d61                     jge      0x58694d
005868EC  66895c242c               mov      word ptr [esp + 0x2c], bx
005868F1  8b542420                 mov      edx, dword ptr [esp + 0x20]
005868F5  66897c242e               mov      word ptr [esp + 0x2e], di
005868FA  3bd0                     cmp      edx, eax
005868FC  7c24                     jl       0x586922
005868FE  8a54241d                 mov      dl, byte ptr [esp + 0x1d]
00586902  84d2                     test     dl, dl
00586904  7504                     jne      0x58690a
00586906  85c0                     test     eax, eax
00586908  7532                     jne      0x58693c
0058690A  85c9                     test     ecx, ecx
0058690C  7e2e                     jle      0x58693c
0058690E  03c1                     add      eax, ecx
00586910  6a00                     push     0
00586912  50                       push     eax
00586913  8b442418                 mov      eax, dword ptr [esp + 0x18]
00586917  8d4c2418                 lea      ecx, [esp + 0x18]
0058691B  ff5008                   call     dword ptr [eax + 8]
0058691E  84c0                     test     al, al
00586920  7416                     je       0x586938
00586922  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
00586926  8b542414                 mov      edx, dword ptr [esp + 0x14]
0058692A  8bc1                     mov      eax, ecx
0058692C  41                       inc      ecx
0058692D  894c2420                 mov      dword ptr [esp + 0x20], ecx
00586931  8b4c242c                 mov      ecx, dword ptr [esp + 0x2c]
00586935  890c82                   mov      dword ptr [edx + eax*4], ecx
00586938  8b442418                 mov      eax, dword ptr [esp + 0x18]
0058693C  8b4e0c                   mov      ecx, dword ptr [esi + 0xc]
0058693F  8b5604                   mov      edx, dword ptr [esi + 4]
00586942  47                       inc      edi
00586943  03ca                     add      ecx, edx
00586945  3bf9                     cmp      edi, ecx
00586947  8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
0058694B  7ca4                     jl       0x5868f1
0058694D  8b5608                   mov      edx, dword ptr [esi + 8]
00586950  8b3e                     mov      edi, dword ptr [esi]
00586952  43                       inc      ebx
00586953  03d7                     add      edx, edi
00586955  3bda                     cmp      ebx, edx
00586957  7c87                     jl       0x5868e0
00586959  5f                       pop      edi
0058695A  8d44240c                 lea      eax, [esp + 0xc]
0058695E  8bcd                     mov      ecx, ebp
00586960  50                       push     eax
00586961  e82a000000               call     0x586990
00586966  8b442410                 mov      eax, dword ptr [esp + 0x10]
0058696A  5e                       pop      esi
0058696B  5d                       pop      ebp
0058696C  c7442404d0387e00         mov      dword ptr [esp + 4], 0x7e38d0
00586974  85c0                     test     eax, eax
00586976  5b                       pop      ebx
00586977  7411                     je       0x58698a
00586979  8a4c240d                 mov      cl, byte ptr [esp + 0xd]
0058697D  84c9                     test     cl, cl
0058697F  7409                     je       0x58698a
00586981  50                       push     eax
00586982  e8b6212400               call     0x7c8b3d
00586987  83c404                   add      esp, 4
0058698A  83c418                   add      esp, 0x18
0058698D  c20400                   ret      4
00586990  53                       push     ebx
00586991  8b5c2408                 mov      ebx, dword ptr [esp + 8]
00586995  55                       push     ebp
00586996  56                       push     esi
00586997  8b6b10                   mov      ebp, dword ptr [ebx + 0x10]
0058699A  57                       push     edi
0058699B  4d                       dec      ebp
0058699C  8bf1                     mov      esi, ecx
0058699E  0f8899000000             js       0x586a3d
005869A4  8b4304                   mov      eax, dword ptr [ebx + 4]
005869A7  8d3cad00000000           lea      edi, [ebp*4]
005869AE  03c7                     add      eax, edi
005869B0  6a01                     push     1
005869B2  50                       push     eax
005869B3  8bce                     mov      ecx, esi
005869B5  e8a61affff               call     0x578460
005869BA  84c0                     test     al, al
005869BC  7478                     je       0x586a36
005869BE  8b4b04                   mov      ecx, dword ptr [ebx + 4]
005869C1  8b96f8000000             mov      edx, dword ptr [esi + 0xf8]
005869C7  8b86f4000000             mov      eax, dword ptr [esi + 0xf4]
005869CD  03cf                     add      ecx, edi
005869CF  8d440201                 lea      eax, [edx + eax + 1]
005869D3  0fbf5102                 movsx    edx, word ptr [ecx + 2]
005869D7  0fbf09                   movsx    ecx, word ptr [ecx]
005869DA  0fafc2                   imul     eax, edx
005869DD  03c1                     add      eax, ecx
005869DF  7904                     jns      0x5869e5
005869E1  33c0                     xor      eax, eax
005869E3  eb0a                     jmp      0x5869ef
005869E5  8b4e6c                   mov      ecx, dword ptr [esi + 0x6c]
005869E8  3bc1                     cmp      eax, ecx
005869EA  7c03                     jl       0x5869ef
005869EC  8d41ff                   lea      eax, [ecx - 1]
005869EF  8d1480                   lea      edx, [eax + eax*4]
005869F2  8b4670                   mov      eax, dword ptr [esi + 0x70]
005869F5  66c704500000             mov      word ptr [eax + edx*2], 0
005869FB  8b4304                   mov      eax, dword ptr [ebx + 4]
005869FE  03c7                     add      eax, edi
00586A00  0fbf4802                 movsx    ecx, word ptr [eax + 2]
00586A04  0fbf10                   movsx    edx, word ptr [eax]
00586A07  c1e109                   shl      ecx, 9
00586A0A  03ca                     add      ecx, edx
00586A0C  7815                     js       0x586a23
00586A0E  81f900000400             cmp      ecx, 0x40000
00586A14  7d0d                     jge      0x586a23
00586A16  8b1524f98700             mov      edx, dword ptr [0x87f924]
00586A1C  8b0c8a                   mov      ecx, dword ptr [edx + ecx*4]
00586A1F  85c9                     test     ecx, ecx
00586A21  750c                     jne      0x586a2f
00586A23  8b00                     mov      eax, dword ptr [eax]
00586A25  b94471ba00               mov      ecx, 0xba7144
00586A2A  a36871ba00               mov      dword ptr [0xba7168], eax
00586A2F  6aff                     push     -1
00586A31  e87a68efff               call     0x47d2b0
00586A36  4d                       dec      ebp
00586A37  0f8967ffffff             jns      0x5869a4
00586A3D  8b7b10                   mov      edi, dword ptr [ebx + 0x10]
00586A40  4f                       dec      edi
00586A41  7867                     js       0x586aaa
00586A43  8b4b04                   mov      ecx, dword ptr [ebx + 4]
00586A46  8d442414                 lea      eax, [esp + 0x14]
00586A4A  6a01                     push     1
00586A4C  50                       push     eax
00586A4D  8b14b9                   mov      edx, dword ptr [ecx + edi*4]
00586A50  8bce                     mov      ecx, esi
00586A52  8954241c                 mov      dword ptr [esp + 0x1c], edx
00586A56  e8051affff               call     0x578460
00586A5B  84c0                     test     al, al
00586A5D  7448                     je       0x586aa7
00586A5F  8b8ef8000000             mov      ecx, dword ptr [esi + 0xf8]
00586A65  8b96f4000000             mov      edx, dword ptr [esi + 0xf4]
00586A6B  8d441101                 lea      eax, [ecx + edx + 1]
00586A6F  0fbf4c2416               movsx    ecx, word ptr [esp + 0x16]
00586A74  0fbf542414               movsx    edx, word ptr [esp + 0x14]
00586A79  0fafc1                   imul     eax, ecx
00586A7C  03c2                     add      eax, edx
00586A7E  7904                     jns      0x586a84
00586A80  33c0                     xor      eax, eax
00586A82  eb0a                     jmp      0x586a8e
00586A84  8b4e6c                   mov      ecx, dword ptr [esi + 0x6c]
00586A87  3bc1                     cmp      eax, ecx
00586A89  7c03                     jl       0x586a8e
00586A8B  8d41ff                   lea      eax, [ecx - 1]
00586A8E  8b4e70                   mov      ecx, dword ptr [esi + 0x70]
00586A91  8d0480                   lea      eax, [eax + eax*4]
00586A94  66833c4100               cmp      word ptr [ecx + eax*2], 0
00586A99  750c                     jne      0x586aa7
00586A9B  8d542414                 lea      edx, [esp + 0x14]
00586A9F  8bce                     mov      ecx, esi
00586AA1  52                       push     edx
00586AA2  e8a9daffff               call     0x584550
00586AA7  4f                       dec      edi
00586AA8  7999                     jns      0x586a43
00586AAA  5f                       pop      edi
00586AAB  5e                       pop      esi
00586AAC  5d                       pop      ebp
00586AAD  5b                       pop      ebx
00586AAE  c20400                   ret      4
00586AB1  90                       nop      
00586AB2  90                       nop      
00586AB3  90                       nop      
00586AB4  90                       nop      
00586AB5  90                       nop      
00586AB6  90                       nop      
00586AB7  90                       nop      
00586AB8  90                       nop      
00586AB9  90                       nop      
00586ABA  90                       nop      
00586ABB  90                       nop      
00586ABC  90                       nop      
00586ABD  90                       nop      
00586ABE  90                       nop      
00586ABF  90                       nop      
00586AC0  83ec0c                   sub      esp, 0xc
00586AC3  8b442414                 mov      eax, dword ptr [esp + 0x14]
00586AC7  53                       push     ebx
00586AC8  8b99f4000000             mov      ebx, dword ptr [ecx + 0xf4]
00586ACE  55                       push     ebp
00586ACF  0fbf28                   movsx    ebp, word ptr [eax]
00586AD2  56                       push     esi
00586AD3  57                       push     edi
00586AD4  0fbf7802                 movsx    edi, word ptr [eax + 2]
00586AD8  f6c301                   test     bl, 1
00586ADB  895c2410                 mov      dword ptr [esp + 0x10], ebx
00586ADF  8bf5                     mov      esi, ebp
00586AE1  7405                     je       0x586ae8
00586AE3  2bf7                     sub      esi, edi
00586AE5  46                       inc      esi
00586AE6  eb02                     jmp      0x586aea
00586AE8  2bf7                     sub      esi, edi
00586AEA  8bc3                     mov      eax, ebx
00586AEC  2bfb                     sub      edi, ebx
00586AEE  99                       cdq      
00586AEF  2bc2                     sub      eax, edx
00586AF1  03fd                     add      edi, ebp
00586AF3  d1fe                     sar      esi, 1
00586AF5  d1f8                     sar      eax, 1
00586AF7  03f0                     add      esi, eax
00586AF9  8b81fc000000             mov      eax, dword ptr [ecx + 0xfc]
00586AFF  8ba900010000             mov      ebp, dword ptr [ecx + 0x100]
00586B05  2bf0                     sub      esi, eax
00586B07  8b8108010000             mov      eax, dword ptr [ecx + 0x108]
00586B0D  2bfd                     sub      edi, ebp
00586B0F  99                       cdq      
00586B10  2bc2                     sub      eax, edx
00586B12  89742414                 mov      dword ptr [esp + 0x14], esi
00586B16  8be8                     mov      ebp, eax
00586B18  8b8104010000             mov      eax, dword ptr [ecx + 0x104]
00586B1E  99                       cdq      
00586B1F  2bc2                     sub      eax, edx
00586B21  897c2418                 mov      dword ptr [esp + 0x18], edi
00586B25  8bd0                     mov      edx, eax
00586B27  8bc6                     mov      eax, esi
00586B29  d1fa                     sar      edx, 1
00586B2B  2bc2                     sub      eax, edx
00586B2D  89542424                 mov      dword ptr [esp + 0x24], edx
00586B31  99                       cdq      
00586B32  8bd8                     mov      ebx, eax
00586B34  8bc7                     mov      eax, edi
00586B36  d1fd                     sar      ebp, 1
00586B38  33da                     xor      ebx, edx
00586B3A  2bc5                     sub      eax, ebp
00586B3C  2bda                     sub      ebx, edx
00586B3E  99                       cdq      
00586B3F  33c2                     xor      eax, edx
00586B41  2bc2                     sub      eax, edx
00586B43  3bd8                     cmp      ebx, eax
00586B45  7d3a                     jge      0x586b81
00586B47  3b742424                 cmp      esi, dword ptr [esp + 0x24]
00586B4B  7d11                     jge      0x586b5e
00586B4D  8a542428                 mov      dl, byte ptr [esp + 0x28]
00586B51  33c0                     xor      eax, eax
00586B53  84d2                     test     dl, dl
00586B55  0f95c0                   setne    al
00586B58  8bf0                     mov      esi, eax
00586B5A  8bc7                     mov      eax, edi
00586B5C  eb47                     jmp      0x586ba5
00586B5E  8a442428                 mov      al, byte ptr [esp + 0x28]
00586B62  84c0                     test     al, al
00586B64  740f                     je       0x586b75
00586B66  8b8104010000             mov      eax, dword ptr [ecx + 0x104]
00586B6C  8d70ff                   lea      esi, [eax - 1]
00586B6F  8b442418                 mov      eax, dword ptr [esp + 0x18]
00586B73  eb30                     jmp      0x586ba5
00586B75  8bb104010000             mov      esi, dword ptr [ecx + 0x104]
00586B7B  8b442418                 mov      eax, dword ptr [esp + 0x18]
00586B7F  eb24                     jmp      0x586ba5
00586B81  3bfd                     cmp      edi, ebp
00586B83  7d0d                     jge      0x586b92
00586B85  8a542428                 mov      dl, byte ptr [esp + 0x28]
00586B89  33c0                     xor      eax, eax
00586B8B  84d2                     test     dl, dl
00586B8D  0f95c0                   setne    al
00586B90  eb0f                     jmp      0x586ba1
00586B92  8a442428                 mov      al, byte ptr [esp + 0x28]
00586B96  84c0                     test     al, al
00586B98  8b8108010000             mov      eax, dword ptr [ecx + 0x108]
00586B9E  7401                     je       0x586ba1
00586BA0  48                       dec      eax
00586BA1  8b742414                 mov      esi, dword ptr [esp + 0x14]
00586BA5  8b91fc000000             mov      edx, dword ptr [ecx + 0xfc]
00586BAB  8b8900010000             mov      ecx, dword ptr [ecx + 0x100]
00586BB1  03c1                     add      eax, ecx
00586BB3  03d6                     add      edx, esi
00586BB5  5f                       pop      edi
00586BB6  5e                       pop      esi
00586BB7  8d4801                   lea      ecx, [eax + 1]
00586BBA  5d                       pop      ebp
00586BBB  d1f9                     sar      ecx, 1
00586BBD  d1f8                     sar      eax, 1
00586BBF  03ca                     add      ecx, edx
00586BC1  2bc2                     sub      eax, edx
00586BC3  8b542404                 mov      edx, dword ptr [esp + 4]
00586BC7  66894c241c               mov      word ptr [esp + 0x1c], cx
00586BCC  03c2                     add      eax, edx
00586BCE  5b                       pop      ebx
00586BCF  668944241a               mov      word ptr [esp + 0x1a], ax
00586BD4  8b442410                 mov      eax, dword ptr [esp + 0x10]
00586BD8  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
00586BDC  8908                     mov      dword ptr [eax], ecx
00586BDE  83c40c                   add      esp, 0xc
00586BE1  c20c00                   ret      0xc
00586BE4  90                       nop      
00586BE5  90                       nop      
00586BE6  90                       nop      
00586BE7  90                       nop      
00586BE8  90                       nop      
00586BE9  90                       nop      
00586BEA  90                       nop      
00586BEB  90                       nop      
00586BEC  90                       nop      
00586BED  90                       nop      
00586BEE  90                       nop      
00586BEF  90                       nop      
00586BF0  83ec34                   sub      esp, 0x34
00586BF3  8b4160                   mov      eax, dword ptr [ecx + 0x60]
00586BF6  894c2420                 mov      dword ptr [esp + 0x20], ecx
00586BFA  48                       dec      eax
