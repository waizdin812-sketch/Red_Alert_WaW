00578540  8b442404                 mov      eax, dword ptr [esp + 4]
00578544  53                       push     ebx
00578545  8a5c240c                 mov      bl, byte ptr [esp + 0xc]
00578549  55                       push     ebp
0057854A  0fbf5026                 movsx    edx, word ptr [eax + 0x26]
0057854E  56                       push     esi
0057854F  33f6                     xor      esi, esi
00578551  57                       push     edi
00578552  0fbf7824                 movsx    edi, word ptr [eax + 0x24]
00578556  84db                     test     bl, bl
00578558  742b                     je       0x578585
0057855A  8a981c010000             mov      bl, byte ptr [eax + 0x11c]
00578560  0fbeb01b010000           movsx    esi, byte ptr [eax + 0x11b]
00578567  84db                     test     bl, bl
00578569  741a                     je       0x578585
0057856B  8b8100010000             mov      eax, dword ptr [ecx + 0x100]
00578571  8b99f4000000             mov      ebx, dword ptr [ecx + 0xf4]
00578577  8d444304                 lea      eax, [ebx + eax*2 + 4]
0057857B  8d1c3a                   lea      ebx, [edx + edi]
0057857E  03c6                     add      eax, esi
00578580  3bd8                     cmp      ebx, eax
00578582  7d01                     jge      0x578585
00578584  46                       inc      esi
00578585  8b9900010000             mov      ebx, dword ptr [ecx + 0x100]
0057858B  8b81f4000000             mov      eax, dword ptr [ecx + 0xf4]
00578591  8d2c3a                   lea      ebp, [edx + edi]
00578594  8d1c58                   lea      ebx, [eax + ebx*2]
00578597  03de                     add      ebx, esi
00578599  3beb                     cmp      ebp, ebx
0057859B  7e49                     jle      0x5785e6
0057859D  8b9908010000             mov      ebx, dword ptr [ecx + 0x108]
005785A3  8ba900010000             mov      ebp, dword ptr [ecx + 0x100]
005785A9  03dd                     add      ebx, ebp
005785AB  8d5c5802                 lea      ebx, [eax + ebx*2 + 2]
005785AF  03de                     add      ebx, esi
005785B1  8d343a                   lea      esi, [edx + edi]
005785B4  3bf3                     cmp      esi, ebx
005785B6  7f2e                     jg       0x5785e6
005785B8  8bb1fc000000             mov      esi, dword ptr [ecx + 0xfc]
005785BE  8b8904010000             mov      ecx, dword ptr [ecx + 0x104]
005785C4  03ce                     add      ecx, esi
005785C6  8bdf                     mov      ebx, edi
005785C8  d1e1                     shl      ecx, 1
005785CA  2bc8                     sub      ecx, eax
005785CC  2bda                     sub      ebx, edx
005785CE  3bd9                     cmp      ebx, ecx
005785D0  7d14                     jge      0x5785e6
005785D2  8d0c36                   lea      ecx, [esi + esi]
005785D5  2bd7                     sub      edx, edi
005785D7  2bc1                     sub      eax, ecx
005785D9  3bd0                     cmp      edx, eax
005785DB  7d09                     jge      0x5785e6
005785DD  5f                       pop      edi
005785DE  5e                       pop      esi
005785DF  5d                       pop      ebp
005785E0  b001                     mov      al, 1
005785E2  5b                       pop      ebx
005785E3  c20800                   ret      8
005785E6  5f                       pop      edi
005785E7  5e                       pop      esi
005785E8  5d                       pop      ebp
005785E9  32c0                     xor      al, al
005785EB  5b                       pop      ebx
005785EC  c20800                   ret      8
005785EF  90                       nop      
005785F0  56                       push     esi
005785F1  8b742408                 mov      esi, dword ptr [esp + 8]
005785F5  6a01                     push     1
005785F7  8b06                     mov      eax, dword ptr [esi]
005785F9  99                       cdq      
005785FA  81e2ff000000             and      edx, 0xff
00578600  03c2                     add      eax, edx
00578602  c1f808                   sar      eax, 8
00578605  668944240c               mov      word ptr [esp + 0xc], ax
0057860A  8b4604                   mov      eax, dword ptr [esi + 4]
0057860D  99                       cdq      
0057860E  81e2ff000000             and      edx, 0xff
00578614  03c2                     add      eax, edx
00578616  8d54240c                 lea      edx, [esp + 0xc]
0057861A  c1f808                   sar      eax, 8
0057861D  668944240e               mov      word ptr [esp + 0xe], ax
00578622  8b44240c                 mov      eax, dword ptr [esp + 0xc]
00578626  52                       push     edx
00578627  89442410                 mov      dword ptr [esp + 0x10], eax
0057862B  e830feffff               call     0x578460
00578630  5e                       pop      esi
00578631  c20400                   ret      4
00578634  90                       nop      
00578635  90                       nop      
00578636  90                       nop      
00578637  90                       nop      
00578638  90                       nop      
00578639  90                       nop      
0057863A  90                       nop      
0057863B  90                       nop      
0057863C  90                       nop      
0057863D  90                       nop      
0057863E  90                       nop      
0057863F  90                       nop      
00578640  8a44240c                 mov      al, byte ptr [esp + 0xc]
00578644  53                       push     ebx
00578645  8b5c240c                 mov      ebx, dword ptr [esp + 0xc]
00578649  55                       push     ebp
0057864A  8b6c240c                 mov      ebp, dword ptr [esp + 0xc]
0057864E  56                       push     esi
0057864F  0fbf5302                 movsx    edx, word ptr [ebx + 2]
00578653  33f6                     xor      esi, esi
00578655  57                       push     edi
00578656  0fbf3b                   movsx    edi, word ptr [ebx]
00578659  84c0                     test     al, al
0057865B  7451                     je       0x5786ae
0057865D  8bc2                     mov      eax, edx
0057865F  c1e009                   shl      eax, 9
00578662  03c7                     add      eax, edi
00578664  7814                     js       0x57867a
00578666  3d00000400               cmp      eax, 0x40000
0057866B  7d0d                     jge      0x57867a
0057866D  8b3524f98700             mov      esi, dword ptr [0x87f924]
00578673  8b0486                   mov      eax, dword ptr [esi + eax*4]
00578676  85c0                     test     eax, eax
00578678  750c                     jne      0x578686
0057867A  8b03                     mov      eax, dword ptr [ebx]
0057867C  a36871ba00               mov      dword ptr [0xba7168], eax
00578681  b84471ba00               mov      eax, 0xba7144
00578686  8a981c010000             mov      bl, byte ptr [eax + 0x11c]
0057868C  0fbeb01b010000           movsx    esi, byte ptr [eax + 0x11b]
00578693  84db                     test     bl, bl
00578695  7417                     je       0x5786ae
00578697  8b4504                   mov      eax, dword ptr [ebp + 4]
0057869A  8b99f4000000             mov      ebx, dword ptr [ecx + 0xf4]
005786A0  8d444304                 lea      eax, [ebx + eax*2 + 4]
005786A4  8d1c3a                   lea      ebx, [edx + edi]
005786A7  03c6                     add      eax, esi
005786A9  3bd8                     cmp      ebx, eax
005786AB  7d01                     jge      0x5786ae
005786AD  46                       inc      esi
005786AE  8b5d04                   mov      ebx, dword ptr [ebp + 4]
005786B1  8b81f4000000             mov      eax, dword ptr [ecx + 0xf4]
005786B7  8d0c3a                   lea      ecx, [edx + edi]
005786BA  8d2c58                   lea      ebp, [eax + ebx*2]
005786BD  03ee                     add      ebp, esi
005786BF  3bcd                     cmp      ecx, ebp
005786C1  7e3d                     jle      0x578700
005786C3  8b6c2414                 mov      ebp, dword ptr [esp + 0x14]
005786C7  8b6d0c                   mov      ebp, dword ptr [ebp + 0xc]
005786CA  03eb                     add      ebp, ebx
005786CC  8d5c6802                 lea      ebx, [eax + ebp*2 + 2]
005786D0  03de                     add      ebx, esi
005786D2  3bcb                     cmp      ecx, ebx
005786D4  7f2a                     jg       0x578700
005786D6  8b742414                 mov      esi, dword ptr [esp + 0x14]
005786DA  8bdf                     mov      ebx, edi
005786DC  2bda                     sub      ebx, edx
005786DE  8b0e                     mov      ecx, dword ptr [esi]
005786E0  8b7608                   mov      esi, dword ptr [esi + 8]
005786E3  03f1                     add      esi, ecx
005786E5  d1e6                     shl      esi, 1
005786E7  2bf0                     sub      esi, eax
005786E9  3bde                     cmp      ebx, esi
005786EB  7d13                     jge      0x578700
005786ED  03c9                     add      ecx, ecx
005786EF  2bd7                     sub      edx, edi
005786F1  2bc1                     sub      eax, ecx
005786F3  3bd0                     cmp      edx, eax
005786F5  7d09                     jge      0x578700
005786F7  5f                       pop      edi
005786F8  5e                       pop      esi
005786F9  5d                       pop      ebp
005786FA  b001                     mov      al, 1
005786FC  5b                       pop      ebx
005786FD  c20c00                   ret      0xc
00578700  5f                       pop      edi
00578701  5e                       pop      esi
00578702  5d                       pop      ebp
00578703  32c0                     xor      al, al
00578705  5b                       pop      ebx
00578706  c20c00                   ret      0xc
00578709  90                       nop      
0057870A  90                       nop      
0057870B  90                       nop      
0057870C  90                       nop      
0057870D  90                       nop      
0057870E  90                       nop      
0057870F  90                       nop      
00578710  51                       push     ecx
00578711  53                       push     ebx
00578712  55                       push     ebp
00578713  56                       push     esi
00578714  8bf1                     mov      esi, ecx
00578716  57                       push     edi
00578717  8b8e00010000             mov      ecx, dword ptr [esi + 0x100]
0057871D  8b9e08010000             mov      ebx, dword ptr [esi + 0x108]
00578723  8bbef4000000             mov      edi, dword ptr [esi + 0xf4]
00578729  8b9620010000             mov      edx, dword ptr [esi + 0x120]
0057872F  8b861c010000             mov      eax, dword ptr [esi + 0x11c]
00578735  03cb                     add      ecx, ebx
00578737  8d4c4f0c                 lea      ecx, [edi + ecx*2 + 0xc]
0057873B  8d1c10                   lea      ebx, [eax + edx]
0057873E  3bd9                     cmp      ebx, ecx
00578740  0f8fc5000000             jg       0x57880b
00578746  8b8e04010000             mov      ecx, dword ptr [esi + 0x104]
0057874C  8b9efc000000             mov      ebx, dword ptr [esi + 0xfc]
00578752  03d9                     add      ebx, ecx
00578754  8be8                     mov      ebp, eax
00578756  d1e3                     shl      ebx, 1
00578758  2bdf                     sub      ebx, edi
0057875A  2bea                     sub      ebp, edx
0057875C  83eb02                   sub      ebx, 2
0057875F  6689442410               mov      word ptr [esp + 0x10], ax
00578764  3beb                     cmp      ebp, ebx
00578766  6689542412               mov      word ptr [esp + 0x12], dx
0057876B  7c4f                     jl       0x5787bc
0057876D  2bc7                     sub      eax, edi
0057876F  8bae1c010000             mov      ebp, dword ptr [esi + 0x11c]
00578775  8b9e20010000             mov      ebx, dword ptr [esi + 0x120]
0057877B  8d5410ff                 lea      edx, [eax + edx - 1]
0057877F  83e201                   and      edx, 1
00578782  80fa01                   cmp      dl, 1
00578785  0f94c0                   sete     al
00578788  33d2                     xor      edx, edx
0057878A  84c0                     test     al, al
0057878C  0f95c2                   setne    dl
0057878F  42                       inc      edx
00578790  2bca                     sub      ecx, edx
00578792  2be9                     sub      ebp, ecx
00578794  03d9                     add      ebx, ecx
00578796  84c0                     test     al, al
00578798  89ae1c010000             mov      dword ptr [esi + 0x11c], ebp
0057879E  8bd5                     mov      edx, ebp
005787A0  899e20010000             mov      dword ptr [esi + 0x120], ebx
005787A6  8bcb                     mov      ecx, ebx
005787A8  7409                     je       0x5787b3
005787AA  41                       inc      ecx
005787AB  898e20010000             mov      dword ptr [esi + 0x120], ecx
005787B1  eb17                     jmp      0x5787ca
005787B3  42                       inc      edx
005787B4  89961c010000             mov      dword ptr [esi + 0x11c], edx
005787BA  eb0e                     jmp      0x5787ca
005787BC  40                       inc      eax
005787BD  4a                       dec      edx
005787BE  89861c010000             mov      dword ptr [esi + 0x11c], eax
005787C4  899620010000             mov      dword ptr [esi + 0x120], edx
005787CA  8d442410                 lea      eax, [esp + 0x10]
005787CE  6a01                     push     1
005787D0  50                       push     eax
005787D1  8bce                     mov      ecx, esi
005787D3  e888fcffff               call     0x578460
005787D8  84c0                     test     al, al
005787DA  7537                     jne      0x578813
005787DC  8b8e00010000             mov      ecx, dword ptr [esi + 0x100]
005787E2  8b9e08010000             mov      ebx, dword ptr [esi + 0x108]
005787E8  8bbef4000000             mov      edi, dword ptr [esi + 0xf4]
005787EE  8b9620010000             mov      edx, dword ptr [esi + 0x120]
005787F4  8b861c010000             mov      eax, dword ptr [esi + 0x11c]
005787FA  03cb                     add      ecx, ebx
005787FC  8d4c4f0c                 lea      ecx, [edi + ecx*2 + 0xc]
00578800  8d1c10                   lea      ebx, [eax + edx]
00578803  3bd9                     cmp      ebx, ecx
00578805  0f8e3bffffff             jle      0x578746
0057880B  33c0                     xor      eax, eax
0057880D  5f                       pop      edi
0057880E  5e                       pop      esi
0057880F  5d                       pop      ebp
00578810  5b                       pop      ebx
00578811  59                       pop      ecx
00578812  c3                       ret      
00578813  0fbf442412               movsx    eax, word ptr [esp + 0x12]
00578818  0fbf542410               movsx    edx, word ptr [esp + 0x10]
0057881D  c1e009                   shl      eax, 9
00578820  03c2                     add      eax, edx
00578822  7814                     js       0x578838
00578824  3d00000400               cmp      eax, 0x40000
00578829  7d0d                     jge      0x578838
0057882B  8b8e3c010000             mov      ecx, dword ptr [esi + 0x13c]
00578831  8b0481                   mov      eax, dword ptr [ecx + eax*4]
00578834  85c0                     test     eax, eax
00578836  75d5                     jne      0x57880d
00578838  8b542410                 mov      edx, dword ptr [esp + 0x10]
0057883C  5f                       pop      edi
0057883D  5e                       pop      esi
0057883E  5d                       pop      ebp
0057883F  89156871ba00             mov      dword ptr [0xba7168], edx
00578845  b84471ba00               mov      eax, 0xba7144
0057884A  5b                       pop      ebx
0057884B  59                       pop      ecx
0057884C  c3                       ret      
0057884D  90                       nop      
0057884E  90                       nop      
0057884F  90                       nop      
00578850  8b8100010000             mov      eax, dword ptr [ecx + 0x100]
00578856  8b91fc000000             mov      edx, dword ptr [ecx + 0xfc]
0057885C  56                       push     esi
0057885D  8d740201                 lea      esi, [edx + eax + 1]
00578861  89b11c010000             mov      dword ptr [ecx + 0x11c], esi
00578867  8bb1f4000000             mov      esi, dword ptr [ecx + 0xf4]
0057886D  2bf2                     sub      esi, edx
0057886F  03f0                     add      esi, eax
00578871  89b120010000             mov      dword ptr [ecx + 0x120], esi
00578877  5e                       pop      esi
00578878  c3                       ret      
00578879  90                       nop      
0057887A  90                       nop      
0057887B  90                       nop      
0057887C  90                       nop      
0057887D  90                       nop      
0057887E  90                       nop      
0057887F  90                       nop      
00578880  8b542408                 mov      edx, dword ptr [esp + 8]
00578884  83ec08                   sub      esp, 8
00578887  83fa01                   cmp      edx, 1
0057888A  53                       push     ebx
0057888B  55                       push     ebp
0057888C  56                       push     esi
0057888D  57                       push     edi
0057888E  7540                     jne      0x5788d0
00578890  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
00578894  0fbf4102                 movsx    eax, word ptr [ecx + 2]
00578898  0fbf11                   movsx    edx, word ptr [ecx]
0057889B  c1e009                   shl      eax, 9
0057889E  03c2                     add      eax, edx
005788A0  7818                     js       0x5788ba
005788A2  3d00000400               cmp      eax, 0x40000
005788A7  7d11                     jge      0x5788ba
005788A9  8b1524f98700             mov      edx, dword ptr [0x87f924]
005788AF  8b0482                   mov      eax, dword ptr [edx + eax*4]
005788B2  85c0                     test     eax, eax
005788B4  0f85ed010000             jne      0x578aa7
005788BA  8b01                     mov      eax, dword ptr [ecx]
005788BC  5f                       pop      edi
005788BD  5e                       pop      esi
005788BE  a36871ba00               mov      dword ptr [0xba7168], eax
005788C3  5d                       pop      ebp
005788C4  b84471ba00               mov      eax, 0xba7144
005788C9  5b                       pop      ebx
005788CA  83c408                   add      esp, 8
005788CD  c20c00                   ret      0xc
005788D0  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
005788D4  8bb9fc000000             mov      edi, dword ptr [ecx + 0xfc]
005788DA  0fbf28                   movsx    ebp, word ptr [eax]
005788DD  0fbf5802                 movsx    ebx, word ptr [eax + 2]
005788E1  8b8100010000             mov      eax, dword ptr [ecx + 0x100]
005788E7  8d743801                 lea      esi, [eax + edi + 1]
005788EB  668974241c               mov      word ptr [esp + 0x1c], si
005788F0  8bb1f4000000             mov      esi, dword ptr [ecx + 0xf4]
005788F6  2bf7                     sub      esi, edi
005788F8  03f0                     add      esi, eax
005788FA  8d0452                   lea      eax, [edx + edx*2]
005788FD  0fbff6                   movsx    esi, si
00578900  8d0480                   lea      eax, [eax + eax*4]
00578903  8d3c80                   lea      edi, [eax + eax*4]
00578906  0fbf44241c               movsx    eax, word ptr [esp + 0x1c]
0057890B  8d3cbf                   lea      edi, [edi + edi*4]
0057890E  89442410                 mov      dword ptr [esp + 0x10], eax
00578912  c1e704                   shl      edi, 4
00578915  2bc5                     sub      eax, ebp
00578917  03c7                     add      eax, edi
00578919  99                       cdq      
0057891A  f77c2420                 idiv     dword ptr [esp + 0x20]
0057891E  8bc6                     mov      eax, esi
00578920  2bc3                     sub      eax, ebx
00578922  03c7                     add      eax, edi
00578924  8b7c2420                 mov      edi, dword ptr [esp + 0x20]
00578928  8954241c                 mov      dword ptr [esp + 0x1c], edx
0057892C  99                       cdq      
0057892D  f7ff                     idiv     edi
0057892F  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
00578933  85c0                     test     eax, eax
00578935  89542420                 mov      dword ptr [esp + 0x20], edx
00578939  7e0a                     jle      0x578945
0057893B  8bd7                     mov      edx, edi
0057893D  2bd0                     sub      edx, eax
0057893F  03ea                     add      ebp, edx
00578941  8b542420                 mov      edx, dword ptr [esp + 0x20]
00578945  85d2                     test     edx, edx
00578947  7e06                     jle      0x57894f
00578949  8bc7                     mov      eax, edi
0057894B  2bc2                     sub      eax, edx
0057894D  03d8                     add      ebx, eax
0057894F  8b542410                 mov      edx, dword ptr [esp + 0x10]
00578953  8a442424                 mov      al, byte ptr [esp + 0x24]
00578957  03f2                     add      esi, edx
00578959  84c0                     test     al, al
0057895B  89742420                 mov      dword ptr [esp + 0x20], esi
0057895F  0f8509010000             jne      0x578a6e
00578965  8b8908010000             mov      ecx, dword ptr [ecx + 0x108]
0057896B  b856555555               mov      eax, 0x55555556
00578970  8d342b                   lea      esi, [ebx + ebp]
00578973  8d1409                   lea      edx, [ecx + ecx]
00578976  f7ea                     imul     edx
00578978  8bc2                     mov      eax, edx
0057897A  c1e81f                   shr      eax, 0x1f
0057897D  03d0                     add      edx, eax
0057897F  8b442420                 mov      eax, dword ptr [esp + 0x20]
00578983  03d0                     add      edx, eax
00578985  3bf2                     cmp      esi, edx
00578987  0f8ce1000000             jl       0x578a6e
0057898D  c1e102                   shl      ecx, 2
00578990  b856555555               mov      eax, 0x55555556
00578995  f7e9                     imul     ecx
00578997  8bca                     mov      ecx, edx
00578999  c1e91f                   shr      ecx, 0x1f
0057899C  03d1                     add      edx, ecx
0057899E  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
005789A2  03d1                     add      edx, ecx
005789A4  3bf2                     cmp      esi, edx
005789A6  7d6a                     jge      0x578a12
005789A8  83ff02                   cmp      edi, 2
005789AB  7e65                     jle      0x578a12
005789AD  8bc7                     mov      eax, edi
005789AF  99                       cdq      
005789B0  2bc2                     sub      eax, edx
005789B2  d1f8                     sar      eax, 1
005789B4  6689442412               mov      word ptr [esp + 0x12], ax
005789B9  8b742412                 mov      esi, dword ptr [esp + 0x12]
005789BD  6689442410               mov      word ptr [esp + 0x10], ax
005789C2  8b7c2410                 mov      edi, dword ptr [esp + 0x10]
005789C6  2bde                     sub      ebx, esi
005789C8  2bef                     sub      ebp, edi
005789CA  0fbfc3                   movsx    eax, bx
005789CD  0fbfd5                   movsx    edx, bp
005789D0  c1e009                   shl      eax, 9
005789D3  03c2                     add      eax, edx
005789D5  66896c2424               mov      word ptr [esp + 0x24], bp
005789DA  66895c2426               mov      word ptr [esp + 0x26], bx
005789DF  7818                     js       0x5789f9
005789E1  3d00000400               cmp      eax, 0x40000
005789E6  7d11                     jge      0x5789f9
005789E8  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
005789EE  8b0481                   mov      eax, dword ptr [ecx + eax*4]
005789F1  85c0                     test     eax, eax
005789F3  0f85ae000000             jne      0x578aa7
005789F9  8b542424                 mov      edx, dword ptr [esp + 0x24]
005789FD  5f                       pop      edi
005789FE  5e                       pop      esi
005789FF  5d                       pop      ebp
