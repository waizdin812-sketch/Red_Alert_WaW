0056E7C0  8b442408                 mov      eax, dword ptr [esp + 8]
0056E7C4  53                       push     ebx
0056E7C5  55                       push     ebp
0056E7C6  33ed                     xor      ebp, ebp
0056E7C8  56                       push     esi
0056E7C9  57                       push     edi
0056E7CA  85c0                     test     eax, eax
0056E7CC  0f8eaa000000             jle      0x56e87c
0056E7D2  8b5c242c                 mov      ebx, dword ptr [esp + 0x2c]
0056E7D6  8b7c2414                 mov      edi, dword ptr [esp + 0x14]
0056E7DA  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056E7DE  33f6                     xor      esi, esi
0056E7E0  85c0                     test     eax, eax
0056E7E2  0f8e87000000             jle      0x56e86f
0056E7E8  668b4702                 mov      ax, word ptr [edi + 2]
0056E7EC  668b0f                   mov      cx, word ptr [edi]
0056E7EF  6603c6                   add      ax, si
0056E7F2  6603cd                   add      cx, bp
0056E7F5  668944242e               mov      word ptr [esp + 0x2e], ax
0056E7FA  66894c242c               mov      word ptr [esp + 0x2c], cx
0056E7FF  0fbfc0                   movsx    eax, ax
0056E802  0fbfc9                   movsx    ecx, cx
0056E805  c1e009                   shl      eax, 9
0056E808  03c1                     add      eax, ecx
0056E80A  7818                     js       0x56e824
0056E80C  3d00000400               cmp      eax, 0x40000
0056E811  7d11                     jge      0x56e824
0056E813  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056E819  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056E81C  85c0                     test     eax, eax
0056E81E  7404                     je       0x56e824
0056E820  8bc8                     mov      ecx, eax
0056E822  eb0e                     jmp      0x56e832
0056E824  8b44242c                 mov      eax, dword ptr [esp + 0x2c]
0056E828  b94471ba00               mov      ecx, 0xba7144
0056E82D  a36871ba00               mov      dword ptr [0xba7168], eax
0056E832  8a442434                 mov      al, byte ptr [esp + 0x34]
0056E836  84c0                     test     al, al
0056E838  7406                     je       0x56e840
0056E83A  837944ff                 cmp      dword ptr [ecx + 0x44], -1
0056E83E  7545                     jne      0x56e885
0056E840  8b542430                 mov      edx, dword ptr [esp + 0x30]
0056E844  8b442428                 mov      eax, dword ptr [esp + 0x28]
0056E848  52                       push     edx
0056E849  8b542428                 mov      edx, dword ptr [esp + 0x28]
0056E84D  53                       push     ebx
0056E84E  50                       push     eax
0056E84F  8b44242c                 mov      eax, dword ptr [esp + 0x2c]
0056E853  52                       push     edx
0056E854  6a00                     push     0
0056E856  6a00                     push     0
0056E858  50                       push     eax
0056E859  e8424cf1ff               call     0x4834a0
0056E85E  84c0                     test     al, al
0056E860  7423                     je       0x56e885
0056E862  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056E866  46                       inc      esi
0056E867  3bf0                     cmp      esi, eax
0056E869  0f8c79ffffff             jl       0x56e7e8
0056E86F  8b442418                 mov      eax, dword ptr [esp + 0x18]
0056E873  45                       inc      ebp
0056E874  3be8                     cmp      ebp, eax
0056E876  0f8c5effffff             jl       0x56e7da
0056E87C  5f                       pop      edi
0056E87D  5e                       pop      esi
0056E87E  5d                       pop      ebp
0056E87F  b001                     mov      al, 1
0056E881  5b                       pop      ebx
0056E882  c22400                   ret      0x24
0056E885  5f                       pop      edi
0056E886  5e                       pop      esi
0056E887  5d                       pop      ebp
0056E888  32c0                     xor      al, al
0056E88A  5b                       pop      ebx
0056E88B  c22400                   ret      0x24
0056E88E  90                       nop      
0056E88F  90                       nop      
0056E890  83ec0c                   sub      esp, 0xc
0056E893  53                       push     ebx
0056E894  8b5c2414                 mov      ebx, dword ptr [esp + 0x14]
0056E898  55                       push     ebp
0056E899  56                       push     esi
0056E89A  668b03                   mov      ax, word ptr [ebx]
0056E89D  57                       push     edi
0056E89E  663b0580d4ab00           cmp      ax, word ptr [0xabd480]
0056E8A5  7511                     jne      0x56e8b8
0056E8A7  668b5302                 mov      dx, word ptr [ebx + 2]
0056E8AB  663b1582d4ab00           cmp      dx, word ptr [0xabd482]
0056E8B2  0f84a9000000             je       0x56e961
0056E8B8  8b91f4000000             mov      edx, dword ptr [ecx + 0xf4]
0056E8BE  0fbff0                   movsx    esi, ax
0056E8C1  0fbf4302                 movsx    eax, word ptr [ebx + 2]
0056E8C5  8d3c30                   lea      edi, [eax + esi]
0056E8C8  3bfa                     cmp      edi, edx
0056E8CA  0f8e91000000             jle      0x56e961
0056E8D0  8bee                     mov      ebp, esi
0056E8D2  2be8                     sub      ebp, eax
0056E8D4  3bea                     cmp      ebp, edx
0056E8D6  0f8d85000000             jge      0x56e961
0056E8DC  2bc6                     sub      eax, esi
0056E8DE  3bc2                     cmp      eax, edx
0056E8E0  7d7f                     jge      0x56e961
0056E8E2  8b81f8000000             mov      eax, dword ptr [ecx + 0xf8]
0056E8E8  8d0c42                   lea      ecx, [edx + eax*2]
0056E8EB  3bf9                     cmp      edi, ecx
0056E8ED  7f72                     jg       0x56e961
0056E8EF  a13802a800               mov      eax, dword ptr [0xa80238]
0056E8F4  33ff                     xor      edi, edi
0056E8F6  85c0                     test     eax, eax
0056E8F8  7e67                     jle      0x56e961
0056E8FA  8b6c2428                 mov      ebp, dword ptr [esp + 0x28]
0056E8FE  8b152c02a800             mov      edx, dword ptr [0xa8022c]
0056E904  8b34ba                   mov      esi, dword ptr [edx + edi*4]
0056E907  85f6                     test     esi, esi
0056E909  744c                     je       0x56e957
0056E90B  8a86f5010000             mov      al, byte ptr [esi + 0x1f5]
0056E911  84c0                     test     al, al
0056E913  7542                     jne      0x56e957
0056E915  8d442410                 lea      eax, [esp + 0x10]
0056E919  8bce                     mov      ecx, esi
0056E91B  50                       push     eax
0056E91C  e80ff6f9ff               call     0x50df30
0056E921  8b08                     mov      ecx, dword ptr [eax]
0056E923  8b1510dcab00             mov      edx, dword ptr [0xabdc10]
0056E929  3bca                     cmp      ecx, edx
0056E92B  751a                     jne      0x56e947
0056E92D  8b5004                   mov      edx, dword ptr [eax + 4]
0056E930  8b0d14dcab00             mov      ecx, dword ptr [0xabdc14]
0056E936  3bd1                     cmp      edx, ecx
0056E938  750d                     jne      0x56e947
0056E93A  8b4008                   mov      eax, dword ptr [eax + 8]
0056E93D  8b0d18dcab00             mov      ecx, dword ptr [0xabdc18]
0056E943  3bc1                     cmp      eax, ecx
0056E945  7410                     je       0x56e957
0056E947  53                       push     ebx
0056E948  8bce                     mov      ecx, esi
0056E94A  e84114f9ff               call     0x4ffd90
0056E94F  83f8ff                   cmp      eax, -1
0056E952  894500                   mov      dword ptr [ebp], eax
0056E955  7516                     jne      0x56e96d
0056E957  a13802a800               mov      eax, dword ptr [0xa80238]
0056E95C  47                       inc      edi
0056E95D  3bf8                     cmp      edi, eax
0056E95F  7c9d                     jl       0x56e8fe
0056E961  5f                       pop      edi
0056E962  5e                       pop      esi
0056E963  5d                       pop      ebp
0056E964  32c0                     xor      al, al
0056E966  5b                       pop      ebx
0056E967  83c40c                   add      esp, 0xc
0056E96A  c20c00                   ret      0xc
0056E96D  8b4e34                   mov      ecx, dword ptr [esi + 0x34]
0056E970  8b442424                 mov      eax, dword ptr [esp + 0x24]
0056E974  5f                       pop      edi
0056E975  5e                       pop      esi
0056E976  8b91b8000000             mov      edx, dword ptr [ecx + 0xb8]
0056E97C  5d                       pop      ebp
0056E97D  8910                     mov      dword ptr [eax], edx
0056E97F  b001                     mov      al, 1
0056E981  5b                       pop      ebx
0056E982  83c40c                   add      esp, 0xc
0056E985  c20c00                   ret      0xc
0056E988  90                       nop      
0056E989  90                       nop      
0056E98A  90                       nop      
0056E98B  90                       nop      
0056E98C  90                       nop      
0056E98D  90                       nop      
0056E98E  90                       nop      
0056E98F  90                       nop      
0056E990  83ec18                   sub      esp, 0x18
0056E993  53                       push     ebx
0056E994  55                       push     ebp
0056E995  56                       push     esi
0056E996  57                       push     edi
0056E997  8b7c242c                 mov      edi, dword ptr [esp + 0x2c]
0056E99B  894c2410                 mov      dword ptr [esp + 0x10], ecx
0056E99F  0fbf4702                 movsx    eax, word ptr [edi + 2]
0056E9A3  0fbf0f                   movsx    ecx, word ptr [edi]
0056E9A6  c1e009                   shl      eax, 9
0056E9A9  03c1                     add      eax, ecx
0056E9AB  7818                     js       0x56e9c5
0056E9AD  3d00000400               cmp      eax, 0x40000
0056E9B2  7d11                     jge      0x56e9c5
0056E9B4  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056E9BA  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056E9BD  85c0                     test     eax, eax
0056E9BF  7404                     je       0x56e9c5
0056E9C1  8bf0                     mov      esi, eax
0056E9C3  eb0c                     jmp      0x56e9d1
0056E9C5  8b07                     mov      eax, dword ptr [edi]
0056E9C7  be4471ba00               mov      esi, 0xba7144
0056E9CC  a36871ba00               mov      dword ptr [0xba7168], eax
0056E9D1  8a442434                 mov      al, byte ptr [esp + 0x34]
0056E9D5  84c0                     test     al, al
0056E9D7  0f85c0000000             jne      0x56ea9d
0056E9DD  8b4638                   mov      eax, dword ptr [esi + 0x38]
0056E9E0  3dffff0000               cmp      eax, 0xffff
0056E9E5  0f847e010000             je       0x56eb69
0056E9EB  3dff000000               cmp      eax, 0xff
0056E9F0  0f8473010000             je       0x56eb69
0056E9F6  8b0d2ceda800             mov      ecx, dword ptr [0xa8ed2c]
0056E9FC  33d2                     xor      edx, edx
0056E9FE  8a961a010000             mov      dl, byte ptr [esi + 0x11a]
0056EA04  8b0481                   mov      eax, dword ptr [ecx + eax*4]
0056EA07  52                       push     edx
0056EA08  8bc8                     mov      ecx, eax
0056EA0A  e8e187fdff               call     0x5471f0
0056EA0F  84c0                     test     al, al
0056EA11  0f8452010000             je       0x56eb69
0056EA17  0fbf07                   movsx    eax, word ptr [edi]
0056EA1A  0fbf4f02                 movsx    ecx, word ptr [edi + 2]
0056EA1E  c1e008                   shl      eax, 8
0056EA21  0580000000               add      eax, 0x80
0056EA26  8d542414                 lea      edx, [esp + 0x14]
0056EA2A  c1e108                   shl      ecx, 8
0056EA2D  8944241c                 mov      dword ptr [esp + 0x1c], eax
0056EA31  81c180000000             add      ecx, 0x80
0056EA37  8d44241c                 lea      eax, [esp + 0x1c]
0056EA3B  894c2420                 mov      dword ptr [esp + 0x20], ecx
0056EA3F  8b0d24738800             mov      ecx, dword ptr [0x887324]
0056EA45  52                       push     edx
0056EA46  50                       push     eax
0056EA47  c744242c00000000         mov      dword ptr [esp + 0x2c], 0
0056EA4F  e8ec361600               call     0x6d2140
0056EA54  0fbe861b010000           movsx    eax, byte ptr [esi + 0x11b]
0056EA5B  8b542414                 mov      edx, dword ptr [esp + 0x14]
0056EA5F  8bc8                     mov      ecx, eax
0056EA61  c1e104                   shl      ecx, 4
0056EA64  2bc8                     sub      ecx, eax
0056EA66  8b442418                 mov      eax, dword ptr [esp + 0x18]
0056EA6A  6a00                     push     0
0056EA6C  f7d9                     neg      ecx
0056EA6E  83ec10                   sub      esp, 0x10
0056EA71  03c1                     add      eax, ecx
0056EA73  8bec                     mov      ebp, esp
0056EA75  8d4a80                   lea      ecx, [edx - 0x80]
0056EA78  8944242c                 mov      dword ptr [esp + 0x2c], eax
0056EA7C  83c080                   add      eax, -0x80
0056EA7F  894d00                   mov      dword ptr [ebp], ecx
0056EA82  8b0d24738800             mov      ecx, dword ptr [0x887324]
0056EA88  ba00010000               mov      edx, 0x100
0056EA8D  894504                   mov      dword ptr [ebp + 4], eax
0056EA90  8bda                     mov      ebx, edx
0056EA92  895508                   mov      dword ptr [ebp + 8], edx
0056EA95  895d0c                   mov      dword ptr [ebp + 0xc], ebx
0056EA98  e8f33c1600               call     0x6d2790
0056EA9D  8b8640010000             mov      eax, dword ptr [esi + 0x140]
0056EAA3  8b5c2430                 mov      ebx, dword ptr [esp + 0x30]
0056EAA7  c1e80d                   shr      eax, 0xd
0056EAAA  2401                     and      al, 1
0056EAAC  3ad8                     cmp      bl, al
0056EAAE  0f84b5000000             je       0x56eb69
0056EAB4  8b9640010000             mov      edx, dword ptr [esi + 0x140]
0056EABA  8acb                     mov      cl, bl
0056EABC  8b4638                   mov      eax, dword ptr [esi + 0x38]
0056EABF  83e101                   and      ecx, 1
0056EAC2  c1e10d                   shl      ecx, 0xd
0056EAC5  80e6df                   and      dh, 0xdf
0056EAC8  83c624                   add      esi, 0x24
0056EACB  0bca                     or       ecx, edx
0056EACD  56                       push     esi
0056EACE  898e1c010000             mov      dword ptr [esi + 0x11c], ecx
0056EAD4  b9e8f78700               mov      ecx, 0x87f7e8
0056EAD9  89442430                 mov      dword ptr [esp + 0x30], eax
0056EADD  e8de660e00               call     0x6551c0
0056EAE2  33f6                     xor      esi, esi
0056EAE4  bd08000000               mov      ebp, 8
0056EAE9  8bce                     mov      ecx, esi
0056EAEB  83e107                   and      ecx, 7
0056EAEE  8d048d88f68900           lea      eax, [ecx*4 + 0x89f688]
0056EAF5  668b0c8d88f68900         mov      cx, word ptr [ecx*4 + 0x89f688]
0056EAFD  668b4002                 mov      ax, word ptr [eax + 2]
0056EB01  66034702                 add      ax, word ptr [edi + 2]
0056EB05  66030f                   add      cx, word ptr [edi]
0056EB08  6689442436               mov      word ptr [esp + 0x36], ax
0056EB0D  66894c2434               mov      word ptr [esp + 0x34], cx
0056EB12  8b542434                 mov      edx, dword ptr [esp + 0x34]
0056EB16  0fbfc0                   movsx    eax, ax
0056EB19  0fbfc9                   movsx    ecx, cx
0056EB1C  c1e009                   shl      eax, 9
0056EB1F  03c1                     add      eax, ecx
0056EB21  89542430                 mov      dword ptr [esp + 0x30], edx
0056EB25  7814                     js       0x56eb3b
0056EB27  3d00000400               cmp      eax, 0x40000
0056EB2C  7d0d                     jge      0x56eb3b
0056EB2E  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
0056EB34  8b0481                   mov      eax, dword ptr [ecx + eax*4]
0056EB37  85c0                     test     eax, eax
0056EB39  750b                     jne      0x56eb46
0056EB3B  89156871ba00             mov      dword ptr [0xba7168], edx
0056EB41  b84471ba00               mov      eax, 0xba7144
0056EB46  8b54242c                 mov      edx, dword ptr [esp + 0x2c]
0056EB4A  8b4838                   mov      ecx, dword ptr [eax + 0x38]
0056EB4D  3bca                     cmp      ecx, edx
0056EB4F  7511                     jne      0x56eb62
0056EB51  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0056EB55  6a01                     push     1
0056EB57  8d442434                 lea      eax, [esp + 0x34]
0056EB5B  53                       push     ebx
0056EB5C  50                       push     eax
0056EB5D  e82efeffff               call     0x56e990
0056EB62  46                       inc      esi
0056EB63  83e607                   and      esi, 7
0056EB66  4d                       dec      ebp
0056EB67  7580                     jne      0x56eae9
0056EB69  5f                       pop      edi
0056EB6A  5e                       pop      esi
0056EB6B  5d                       pop      ebp
0056EB6C  5b                       pop      ebx
0056EB6D  83c418                   add      esp, 0x18
0056EB70  c20c00                   ret      0xc
0056EB73  90                       nop      
0056EB74  90                       nop      
0056EB75  90                       nop      
0056EB76  90                       nop      
0056EB77  90                       nop      
0056EB78  90                       nop      
0056EB79  90                       nop      
0056EB7A  90                       nop      
0056EB7B  90                       nop      
0056EB7C  90                       nop      
0056EB7D  90                       nop      
0056EB7E  90                       nop      
0056EB7F  90                       nop      
0056EB80  83ec18                   sub      esp, 0x18
0056EB83  53                       push     ebx
0056EB84  55                       push     ebp
0056EB85  56                       push     esi
0056EB86  57                       push     edi
0056EB87  8b7c242c                 mov      edi, dword ptr [esp + 0x2c]
0056EB8B  894c2410                 mov      dword ptr [esp + 0x10], ecx
0056EB8F  0fbf4702                 movsx    eax, word ptr [edi + 2]
0056EB93  0fbf0f                   movsx    ecx, word ptr [edi]
0056EB96  c1e009                   shl      eax, 9
0056EB99  03c1                     add      eax, ecx
0056EB9B  7818                     js       0x56ebb5
0056EB9D  3d00000400               cmp      eax, 0x40000
0056EBA2  7d11                     jge      0x56ebb5
0056EBA4  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056EBAA  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056EBAD  85c0                     test     eax, eax
0056EBAF  7404                     je       0x56ebb5
0056EBB1  8bf0                     mov      esi, eax
0056EBB3  eb0c                     jmp      0x56ebc1
0056EBB5  8b07                     mov      eax, dword ptr [edi]
0056EBB7  be4471ba00               mov      esi, 0xba7144
0056EBBC  a36871ba00               mov      dword ptr [0xba7168], eax
0056EBC1  8a44243c                 mov      al, byte ptr [esp + 0x3c]
0056EBC5  8b6c2430                 mov      ebp, dword ptr [esp + 0x30]
0056EBC9  84c0                     test     al, al
0056EBCB  0f8598000000             jne      0x56ec69
0056EBD1  0fbf0f                   movsx    ecx, word ptr [edi]
0056EBD4  0fbf5702                 movsx    edx, word ptr [edi + 2]
0056EBD8  c1e108                   shl      ecx, 8
0056EBDB  81c180000000             add      ecx, 0x80
0056EBE1  8d442414                 lea      eax, [esp + 0x14]
0056EBE5  894c241c                 mov      dword ptr [esp + 0x1c], ecx
0056EBE9  8d4c241c                 lea      ecx, [esp + 0x1c]
0056EBED  c1e208                   shl      edx, 8
0056EBF0  50                       push     eax
0056EBF1  81c280000000             add      edx, 0x80
0056EBF7  51                       push     ecx
0056EBF8  8b0d24738800             mov      ecx, dword ptr [0x887324]
0056EBFE  89542428                 mov      dword ptr [esp + 0x28], edx
0056EC02  c744242c00000000         mov      dword ptr [esp + 0x2c], 0
0056EC0A  e831351600               call     0x6d2140
0056EC0F  0fbe861b010000           movsx    eax, byte ptr [esi + 0x11b]
0056EC16  8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056EC1A  8bd0                     mov      edx, eax
0056EC1C  c1e204                   shl      edx, 4
0056EC1F  6a00                     push     0
0056EC21  2bd0                     sub      edx, eax
0056EC23  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056EC27  83ec10                   sub      esp, 0x10
0056EC2A  f7da                     neg      edx
0056EC2C  8bec                     mov      ebp, esp
0056EC2E  03c2                     add      eax, edx
0056EC30  83c180                   add      ecx, -0x80
0056EC33  8944242c                 mov      dword ptr [esp + 0x2c], eax
0056EC37  894d00                   mov      dword ptr [ebp], ecx
0056EC3A  8b0d24738800             mov      ecx, dword ptr [0x887324]
0056EC40  83c080                   add      eax, -0x80
0056EC43  ba00010000               mov      edx, 0x100
0056EC48  894504                   mov      dword ptr [ebp + 4], eax
0056EC4B  8bda                     mov      ebx, edx
0056EC4D  895508                   mov      dword ptr [ebp + 8], edx
0056EC50  895d0c                   mov      dword ptr [ebp + 0xc], ebx
0056EC53  e8383b1600               call     0x6d2790
0056EC58  8b5e38                   mov      ebx, dword ptr [esi + 0x38]
0056EC5B  8b6c2430                 mov      ebp, dword ptr [esp + 0x30]
0056EC5F  3beb                     cmp      ebp, ebx
0056EC61  0f84c2000000             je       0x56ed29
0056EC67  eb04                     jmp      0x56ec6d
0056EC69  8b5c2434                 mov      ebx, dword ptr [esp + 0x34]
0056EC6D  396e38                   cmp      dword ptr [esi + 0x38], ebp
0056EC70  0f84b3000000             je       0x56ed29
0056EC76  8b542438                 mov      edx, dword ptr [esp + 0x38]
0056EC7A  8bce                     mov      ecx, esi
0056EC7C  52                       push     edx
0056EC7D  896e38                   mov      dword ptr [esi + 0x38], ebp
0056EC80  e82be6f0ff               call     0x47d2b0
0056EC85  83c624                   add      esi, 0x24
0056EC88  b9e8f78700               mov      ecx, 0x87f7e8
0056EC8D  56                       push     esi
0056EC8E  e82d650e00               call     0x6551c0
0056EC93  33f6                     xor      esi, esi
0056EC95  c744243008000000         mov      dword ptr [esp + 0x30], 8
0056EC9D  8bc6                     mov      eax, esi
0056EC9F  83e007                   and      eax, 7
0056ECA2  668b0c8588f68900         mov      cx, word ptr [eax*4 + 0x89f688]
0056ECAA  8d048588f68900           lea      eax, [eax*4 + 0x89f688]
0056ECB1  66030f                   add      cx, word ptr [edi]
0056ECB4  668b4002                 mov      ax, word ptr [eax + 2]
0056ECB8  66034702                 add      ax, word ptr [edi + 2]
0056ECBC  66894c243c               mov      word ptr [esp + 0x3c], cx
0056ECC1  0fbfc9                   movsx    ecx, cx
0056ECC4  668944243e               mov      word ptr [esp + 0x3e], ax
0056ECC9  8b54243c                 mov      edx, dword ptr [esp + 0x3c]
0056ECCD  0fbfc0                   movsx    eax, ax
0056ECD0  c1e009                   shl      eax, 9
0056ECD3  03c1                     add      eax, ecx
0056ECD5  8954242c                 mov      dword ptr [esp + 0x2c], edx
0056ECD9  7814                     js       0x56ecef
0056ECDB  3d00000400               cmp      eax, 0x40000
0056ECE0  7d0d                     jge      0x56ecef
0056ECE2  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
0056ECE8  8b0481                   mov      eax, dword ptr [ecx + eax*4]
0056ECEB  85c0                     test     eax, eax
0056ECED  750b                     jne      0x56ecfa
0056ECEF  89156871ba00             mov      dword ptr [0xba7168], edx
0056ECF5  b84471ba00               mov      eax, 0xba7144
0056ECFA  395838                   cmp      dword ptr [eax + 0x38], ebx
0056ECFD  7517                     jne      0x56ed16
0056ECFF  8b542438                 mov      edx, dword ptr [esp + 0x38]
0056ED03  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0056ED07  6a01                     push     1
0056ED09  52                       push     edx
0056ED0A  53                       push     ebx
0056ED0B  8d442438                 lea      eax, [esp + 0x38]
0056ED0F  55                       push     ebp
0056ED10  50                       push     eax
0056ED11  e86afeffff               call     0x56eb80
0056ED16  8b442430                 mov      eax, dword ptr [esp + 0x30]
0056ED1A  46                       inc      esi
0056ED1B  83e607                   and      esi, 7
0056ED1E  48                       dec      eax
0056ED1F  89442430                 mov      dword ptr [esp + 0x30], eax
0056ED23  0f8574ffffff             jne      0x56ec9d
0056ED29  5f                       pop      edi
0056ED2A  5e                       pop      esi
0056ED2B  5d                       pop      ebp
0056ED2C  5b                       pop      ebx
0056ED2D  83c418                   add      esp, 0x18
0056ED30  c21400                   ret      0x14
0056ED33  90                       nop      
0056ED34  90                       nop      
0056ED35  90                       nop      
0056ED36  90                       nop      
0056ED37  90                       nop      
0056ED38  90                       nop      
0056ED39  90                       nop      
0056ED3A  90                       nop      
0056ED3B  90                       nop      
0056ED3C  90                       nop      
0056ED3D  90                       nop      
0056ED3E  90                       nop      
0056ED3F  90                       nop      
0056ED40  8b442408                 mov      eax, dword ptr [esp + 8]
0056ED44  56                       push     esi
0056ED45  8b742408                 mov      esi, dword ptr [esp + 8]
0056ED49  83e007                   and      eax, 7
0056ED4C  668b148588f68900         mov      dx, word ptr [eax*4 + 0x89f688]
0056ED54  8d048588f68900           lea      eax, [eax*4 + 0x89f688]
0056ED5B  660316                   add      dx, word ptr [esi]
0056ED5E  668b4002                 mov      ax, word ptr [eax + 2]
0056ED62  66034602                 add      ax, word ptr [esi + 2]
0056ED66  668954240c               mov      word ptr [esp + 0xc], dx
0056ED6B  0fbfd2                   movsx    edx, dx
0056ED6E  668944240e               mov      word ptr [esp + 0xe], ax
0056ED73  8b74240c                 mov      esi, dword ptr [esp + 0xc]
0056ED77  0fbfc0                   movsx    eax, ax
0056ED7A  c1e009                   shl      eax, 9
0056ED7D  03c2                     add      eax, edx
0056ED7F  8974240c                 mov      dword ptr [esp + 0xc], esi
0056ED83  7814                     js       0x56ed99
0056ED85  3d00000400               cmp      eax, 0x40000
0056ED8A  7d0d                     jge      0x56ed99
0056ED8C  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056ED92  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056ED95  85c0                     test     eax, eax
0056ED97  750b                     jne      0x56eda4
0056ED99  89356871ba00             mov      dword ptr [0xba7168], esi
0056ED9F  b84471ba00               mov      eax, 0xba7144
0056EDA4  f6804001000080           test     byte ptr [eax + 0x140], 0x80
0056EDAB  7420                     je       0x56edcd
0056EDAD  8a901e010000             mov      dl, byte ptr [eax + 0x11e]
0056EDB3  80fa03                   cmp      dl, 3
0056EDB6  760e                     jbe      0x56edc6
0056EDB8  80fa05                   cmp      dl, 5
0056EDBB  7510                     jne      0x56edcd
0056EDBD  c6801e01000006           mov      byte ptr [eax + 0x11e], 6
0056EDC4  eb07                     jmp      0x56edcd
0056EDC6  c6801e01000004           mov      byte ptr [eax + 0x11e], 4
0056EDCD  8b4038                   mov      eax, dword ptr [eax + 0x38]
0056EDD0  8b351cadab00             mov      esi, dword ptr [0xabad1c]
0056EDD6  8b15e8c1ab00             mov      edx, dword ptr [0xabc1e8]
0056EDDC  2bc6                     sub      eax, esi
0056EDDE  40                       inc      eax
0056EDDF  3bc2                     cmp      eax, edx
0056EDE1  744b                     je       0x56ee2e
0056EDE3  3b05380eaa00             cmp      eax, dword ptr [0xaa0e38]
0056EDE9  7443                     je       0x56ee2e
0056EDEB  8b1530adab00             mov      edx, dword ptr [0xabad30]
0056EDF1  3bc2                     cmp      eax, edx
0056EDF3  7517                     jne      0x56ee0c
0056EDF5  6a00                     push     0
0056EDF7  6aff                     push     -1
0056EDF9  03d6                     add      edx, esi
0056EDFB  6aff                     push     -1
0056EDFD  8d442418                 lea      eax, [esp + 0x18]
0056EE01  52                       push     edx
0056EE02  50                       push     eax
0056EE03  e878fdffff               call     0x56eb80
0056EE08  5e                       pop      esi
0056EE09  c20800                   ret      8
0056EE0C  57                       push     edi
0056EE0D  8d7a02                   lea      edi, [edx + 2]
0056EE10  3bc7                     cmp      eax, edi
0056EE12  5f                       pop      edi
0056EE13  7527                     jne      0x56ee3c
0056EE15  6a00                     push     0
0056EE17  6aff                     push     -1
0056EE19  8d543202                 lea      edx, [edx + esi + 2]
0056EE1D  6aff                     push     -1
0056EE1F  8d442418                 lea      eax, [esp + 0x18]
0056EE23  52                       push     edx
0056EE24  50                       push     eax
0056EE25  e856fdffff               call     0x56eb80
0056EE2A  5e                       pop      esi
0056EE2B  c20800                   ret      8
0056EE2E  6a00                     push     0
0056EE30  8d542410                 lea      edx, [esp + 0x10]
0056EE34  6a01                     push     1
0056EE36  52                       push     edx
0056EE37  e854fbffff               call     0x56e990
0056EE3C  5e                       pop      esi
0056EE3D  c20800                   ret      8
0056EE40  8b442408                 mov      eax, dword ptr [esp + 8]
0056EE44  56                       push     esi
0056EE45  8b742408                 mov      esi, dword ptr [esp + 8]
0056EE49  83e007                   and      eax, 7
0056EE4C  668b148588f68900         mov      dx, word ptr [eax*4 + 0x89f688]
0056EE54  8d048588f68900           lea      eax, [eax*4 + 0x89f688]
0056EE5B  660316                   add      dx, word ptr [esi]
0056EE5E  668b4002                 mov      ax, word ptr [eax + 2]
0056EE62  66034602                 add      ax, word ptr [esi + 2]
0056EE66  668954240c               mov      word ptr [esp + 0xc], dx
0056EE6B  0fbfd2                   movsx    edx, dx
0056EE6E  668944240e               mov      word ptr [esp + 0xe], ax
0056EE73  8b74240c                 mov      esi, dword ptr [esp + 0xc]
0056EE77  0fbfc0                   movsx    eax, ax
0056EE7A  c1e009                   shl      eax, 9
0056EE7D  03c2                     add      eax, edx
0056EE7F  8974240c                 mov      dword ptr [esp + 0xc], esi
0056EE83  7814                     js       0x56ee99
0056EE85  3d00000400               cmp      eax, 0x40000
0056EE8A  7d0d                     jge      0x56ee99
0056EE8C  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056EE92  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056EE95  85c0                     test     eax, eax
0056EE97  750b                     jne      0x56eea4
0056EE99  89356871ba00             mov      dword ptr [0xba7168], esi
0056EE9F  b84471ba00               mov      eax, 0xba7144
0056EEA4  f6804001000080           test     byte ptr [eax + 0x140], 0x80
0056EEAB  7420                     je       0x56eecd
0056EEAD  8a901e010000             mov      dl, byte ptr [eax + 0x11e]
0056EEB3  80fa03                   cmp      dl, 3
0056EEB6  760e                     jbe      0x56eec6
0056EEB8  80fa04                   cmp      dl, 4
0056EEBB  7510                     jne      0x56eecd
0056EEBD  c6801e01000006           mov      byte ptr [eax + 0x11e], 6
0056EEC4  eb07                     jmp      0x56eecd
0056EEC6  c6801e01000005           mov      byte ptr [eax + 0x11e], 5
0056EECD  8b4038                   mov      eax, dword ptr [eax + 0x38]
0056EED0  8b351cadab00             mov      esi, dword ptr [0xabad1c]
0056EED6  8b15b4c2ab00             mov      edx, dword ptr [0xabc2b4]
0056EEDC  2bc6                     sub      eax, esi
0056EEDE  40                       inc      eax
0056EEDF  3bc2                     cmp      eax, edx
0056EEE1  744d                     je       0x56ef30
0056EEE3  3b053011aa00             cmp      eax, dword ptr [0xaa1130]
0056EEE9  7445                     je       0x56ef30
0056EEEB  8b1530adab00             mov      edx, dword ptr [0xabad30]
0056EEF1  3bc2                     cmp      eax, edx
0056EEF3  7519                     jne      0x56ef0e
0056EEF5  6a00                     push     0
0056EEF7  6aff                     push     -1
0056EEF9  8d443201                 lea      eax, [edx + esi + 1]
0056EEFD  6aff                     push     -1
0056EEFF  8d542418                 lea      edx, [esp + 0x18]
0056EF03  50                       push     eax
0056EF04  52                       push     edx
0056EF05  e876fcffff               call     0x56eb80
0056EF0A  5e                       pop      esi
0056EF0B  c20800                   ret      8
0056EF0E  57                       push     edi
0056EF0F  8d7a01                   lea      edi, [edx + 1]
0056EF12  3bc7                     cmp      eax, edi
0056EF14  5f                       pop      edi
0056EF15  7527                     jne      0x56ef3e
0056EF17  6a00                     push     0
0056EF19  6aff                     push     -1
0056EF1B  8d443202                 lea      eax, [edx + esi + 2]
0056EF1F  6aff                     push     -1
0056EF21  8d542418                 lea      edx, [esp + 0x18]
0056EF25  50                       push     eax
0056EF26  52                       push     edx
0056EF27  e854fcffff               call     0x56eb80
0056EF2C  5e                       pop      esi
0056EF2D  c20800                   ret      8
0056EF30  6a00                     push     0
0056EF32  8d442410                 lea      eax, [esp + 0x10]
0056EF36  6a01                     push     1
0056EF38  50                       push     eax
0056EF39  e852faffff               call     0x56e990
0056EF3E  5e                       pop      esi
0056EF3F  c20800                   ret      8
0056EF42  90                       nop      
0056EF43  90                       nop      
0056EF44  90                       nop      
0056EF45  90                       nop      
0056EF46  90                       nop      
0056EF47  90                       nop      
0056EF48  90                       nop      
0056EF49  90                       nop      
0056EF4A  90                       nop      
0056EF4B  90                       nop      
0056EF4C  90                       nop      
0056EF4D  90                       nop      
0056EF4E  90                       nop      
0056EF4F  90                       nop      
0056EF50  83ec08                   sub      esp, 8
0056EF53  53                       push     ebx
0056EF54  56                       push     esi
0056EF55  57                       push     edi
0056EF56  8b7c241c                 mov      edi, dword ptr [esp + 0x1c]
0056EF5A  8bc7                     mov      eax, edi
0056EF5C  8bd9                     mov      ebx, ecx
0056EF5E  83e007                   and      eax, 7
0056EF61  8d54241c                 lea      edx, [esp + 0x1c]
0056EF65  8d0c8588f68900           lea      ecx, [eax*4 + 0x89f688]
0056EF6C  51                       push     ecx
0056EF6D  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
0056EF71  52                       push     edx
0056EF72  e899e5ebff               call     0x42d510
0056EF77  8b08                     mov      ecx, dword ptr [eax]
0056EF79  894c241c                 mov      dword ptr [esp + 0x1c], ecx
0056EF7D  894c240c                 mov      dword ptr [esp + 0xc], ecx
0056EF81  0fbf44241e               movsx    eax, word ptr [esp + 0x1e]
0056EF86  0fbfd1                   movsx    edx, cx
0056EF89  c1e009                   shl      eax, 9
0056EF8C  03c2                     add      eax, edx
0056EF8E  7818                     js       0x56efa8
0056EF90  3d00000400               cmp      eax, 0x40000
0056EF95  7d11                     jge      0x56efa8
0056EF97  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056EF9D  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056EFA0  85c0                     test     eax, eax
0056EFA2  7404                     je       0x56efa8
0056EFA4  8bf0                     mov      esi, eax
0056EFA6  eb0b                     jmp      0x56efb3
0056EFA8  890d6871ba00             mov      dword ptr [0xba7168], ecx
0056EFAE  be4471ba00               mov      esi, 0xba7144
0056EFB3  f6864001000080           test     byte ptr [esi + 0x140], 0x80
0056EFBA  744b                     je       0x56f007
0056EFBC  8a861e010000             mov      al, byte ptr [esi + 0x11e]
0056EFC2  3c06                     cmp      al, 6
0056EFC4  763a                     jbe      0x56f000
0056EFC6  3c08                     cmp      al, 8
0056EFC8  753d                     jne      0x56f007
0056EFCA  8d44240c                 lea      eax, [esp + 0xc]
0056EFCE  57                       push     edi
0056EFCF  50                       push     eax
0056EFD0  8bcb                     mov      ecx, ebx
0056EFD2  e879ffffff               call     0x56ef50
0056EFD7  6a00                     push     0
0056EFD9  6a00                     push     0
0056EFDB  8bce                     mov      ecx, esi
0056EFDD  e88ef4f0ff               call     0x47e470
0056EFE2  8d4e24                   lea      ecx, [esi + 0x24]
0056EFE5  c6861e01000000           mov      byte ptr [esi + 0x11e], 0
0056EFEC  51                       push     ecx
0056EFED  b9e8f78700               mov      ecx, 0x87f7e8
0056EFF2  c74644ffffffff           mov      dword ptr [esi + 0x44], 0xffffffff
0056EFF9  e8c2610e00               call     0x6551c0
0056EFFE  eb07                     jmp      0x56f007
0056F000  c6861e01000007           mov      byte ptr [esi + 0x11e], 7
0056F007  8b4638                   mov      eax, dword ptr [esi + 0x38]
0056F00A  8b151cadab00             mov      edx, dword ptr [0xabad1c]
0056F010  8b0de8c1ab00             mov      ecx, dword ptr [0xabc1e8]
0056F016  2bc2                     sub      eax, edx
0056F018  40                       inc      eax
0056F019  3bc1                     cmp      eax, ecx
0056F01B  0f84ab020000             je       0x56f2cc
0056F021  3b05380eaa00             cmp      eax, dword ptr [0xaa0e38]
0056F027  0f849f020000             je       0x56f2cc
0056F02D  8b0d30adab00             mov      ecx, dword ptr [0xabad30]
0056F033  3bc1                     cmp      eax, ecx
0056F035  0f8471020000             je       0x56f2ac
0056F03B  55                       push     ebp
0056F03C  8d6902                   lea      ebp, [ecx + 2]
0056F03F  3bc5                     cmp      eax, ebp
0056F041  5d                       pop      ebp
0056F042  0f8464020000             je       0x56f2ac
0056F048  83c103                   add      ecx, 3
0056F04B  3bc1                     cmp      eax, ecx
0056F04D  0f8589020000             jne      0x56f2dc
0056F053  8d54240c                 lea      edx, [esp + 0xc]
0056F057  57                       push     edi
0056F058  52                       push     edx
0056F059  8bcb                     mov      ecx, ebx
0056F05B  e8f0feffff               call     0x56ef50
0056F060  f6861a01000001           test     byte ptr [esi + 0x11a], 1
0056F067  0f8461010000             je       0x56f1ce
0056F06D  8b44240c                 mov      eax, dword ptr [esp + 0xc]
0056F071  8d48ff                   lea      ecx, [eax - 1]
0056F074  8b44240e                 mov      eax, dword ptr [esp + 0xe]
0056F078  668944241e               mov      word ptr [esp + 0x1e], ax
0056F07D  66894c241c               mov      word ptr [esp + 0x1c], cx
0056F082  0fbfc0                   movsx    eax, ax
0056F085  0fbfc9                   movsx    ecx, cx
0056F088  c1e009                   shl      eax, 9
0056F08B  03c1                     add      eax, ecx
0056F08D  7818                     js       0x56f0a7
0056F08F  3d00000400               cmp      eax, 0x40000
0056F094  7d11                     jge      0x56f0a7
0056F096  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056F09C  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056F09F  85c0                     test     eax, eax
0056F0A1  7404                     je       0x56f0a7
0056F0A3  8bc8                     mov      ecx, eax
0056F0A5  eb0e                     jmp      0x56f0b5
0056F0A7  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056F0AB  b94471ba00               mov      ecx, 0xba7144
0056F0B0  a36871ba00               mov      dword ptr [0xba7168], eax
0056F0B5  e8b6ecf0ff               call     0x47dd70
0056F0BA  8b54240e                 mov      edx, dword ptr [esp + 0xe]
0056F0BE  8b4c240c                 mov      ecx, dword ptr [esp + 0xc]
0056F0C2  49                       dec      ecx
0056F0C3  8d42ff                   lea      eax, [edx - 1]
0056F0C6  66894c241c               mov      word ptr [esp + 0x1c], cx
0056F0CB  668944241e               mov      word ptr [esp + 0x1e], ax
0056F0D0  0fbfc0                   movsx    eax, ax
0056F0D3  0fbfc9                   movsx    ecx, cx
0056F0D6  c1e009                   shl      eax, 9
0056F0D9  03c1                     add      eax, ecx
0056F0DB  7818                     js       0x56f0f5
0056F0DD  3d00000400               cmp      eax, 0x40000
0056F0E2  7d11                     jge      0x56f0f5
0056F0E4  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056F0EA  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056F0ED  85c0                     test     eax, eax
0056F0EF  7404                     je       0x56f0f5
0056F0F1  8bc8                     mov      ecx, eax
0056F0F3  eb0e                     jmp      0x56f103
0056F0F5  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056F0F9  b94471ba00               mov      ecx, 0xba7144
0056F0FE  a36871ba00               mov      dword ptr [0xba7168], eax
0056F103  e868ecf0ff               call     0x47dd70
0056F108  8b54240e                 mov      edx, dword ptr [esp + 0xe]
0056F10C  8b4c240c                 mov      ecx, dword ptr [esp + 0xc]
0056F110  49                       dec      ecx
0056F111  8d4201                   lea      eax, [edx + 1]
0056F114  66894c241c               mov      word ptr [esp + 0x1c], cx
0056F119  668944241e               mov      word ptr [esp + 0x1e], ax
0056F11E  0fbfc0                   movsx    eax, ax
0056F121  0fbfc9                   movsx    ecx, cx
0056F124  c1e009                   shl      eax, 9
0056F127  03c1                     add      eax, ecx
0056F129  7818                     js       0x56f143
0056F12B  3d00000400               cmp      eax, 0x40000
0056F130  7d11                     jge      0x56f143
0056F132  8b1524f98700             mov      edx, dword ptr [0x87f924]
0056F138  8b0482                   mov      eax, dword ptr [edx + eax*4]
0056F13B  85c0                     test     eax, eax
0056F13D  7404                     je       0x56f143
0056F13F  8bc8                     mov      ecx, eax
0056F141  eb0e                     jmp      0x56f151
0056F143  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056F147  b94471ba00               mov      ecx, 0xba7144
0056F14C  a36871ba00               mov      dword ptr [0xba7168], eax
0056F151  e81aecf0ff               call     0x47dd70
0056F156  8b44240e                 mov      eax, dword ptr [esp + 0xe]
0056F15A  8b4c240c                 mov      ecx, dword ptr [esp + 0xc]
0056F15E  668944241e               mov      word ptr [esp + 0x1e], ax
0056F163  49                       dec      ecx
0056F164  0fbfc0                   movsx    eax, ax
0056F167  0fbfd1                   movsx    edx, cx
0056F16A  c1e009                   shl      eax, 9
0056F16D  03c2                     add      eax, edx
0056F16F  66894c241c               mov      word ptr [esp + 0x1c], cx
0056F174  7814                     js       0x56f18a
0056F176  3d00000400               cmp      eax, 0x40000
0056F17B  7d0d                     jge      0x56f18a
0056F17D  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
0056F183  8b0481                   mov      eax, dword ptr [ecx + eax*4]
0056F186  85c0                     test     eax, eax
0056F188  750f                     jne      0x56f199
0056F18A  8b54241c                 mov      edx, dword ptr [esp + 0x1c]
0056F18E  b84471ba00               mov      eax, 0xba7144
0056F193  89156871ba00             mov      dword ptr [0xba7168], edx
0056F199  6a00                     push     0
0056F19B  0fbe801b010000           movsx    eax, byte ptr [eax + 0x11b]
0056F1A2  8b0d1cadab00             mov      ecx, dword ptr [0xabad1c]
0056F1A8  8b1530adab00             mov      edx, dword ptr [0xabad30]
0056F1AE  83e804                   sub      eax, 4
0056F1B1  50                       push     eax
0056F1B2  8d440a03                 lea      eax, [edx + ecx + 3]
0056F1B6  6aff                     push     -1
0056F1B8  8d4c2418                 lea      ecx, [esp + 0x18]
0056F1BC  50                       push     eax
0056F1BD  51                       push     ecx
0056F1BE  8bcb                     mov      ecx, ebx
0056F1C0  e8bbf9ffff               call     0x56eb80
0056F1C5  5f                       pop      edi
0056F1C6  5e                       pop      esi
0056F1C7  5b                       pop      ebx
0056F1C8  83c408                   add      esp, 8
0056F1CB  c20800                   ret      8
0056F1CE  8b44240e                 mov      eax, dword ptr [esp + 0xe]
0056F1D2  8b4c240c                 mov      ecx, dword ptr [esp + 0xc]
0056F1D6  668944241e               mov      word ptr [esp + 0x1e], ax
0056F1DB  66894c241c               mov      word ptr [esp + 0x1c], cx
0056F1E0  0fbfc0                   movsx    eax, ax
0056F1E3  0fbfd1                   movsx    edx, cx
0056F1E6  c1e009                   shl      eax, 9
0056F1E9  03c2                     add      eax, edx
0056F1EB  7818                     js       0x56f205
0056F1ED  3d00000400               cmp      eax, 0x40000
0056F1F2  7d11                     jge      0x56f205
0056F1F4  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
0056F1FA  8b0481                   mov      eax, dword ptr [ecx + eax*4]
0056F1FD  85c0                     test     eax, eax
