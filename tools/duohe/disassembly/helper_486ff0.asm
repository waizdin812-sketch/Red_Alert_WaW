00486FF0  56                       push     esi
00486FF1  57                       push     edi
00486FF2  8bf9                     mov      edi, ecx
00486FF4  6a01                     push     1
00486FF6  57                       push     edi
00486FF7  b9e8f78700               mov      ecx, 0x87f7e8
00486FFC  e83f150f00               call     0x578540
00487001  84c0                     test     al, al
00487003  7505                     jne      0x48700a
00487005  5f                       pop      edi
00487006  b001                     mov      al, 1
00487008  5e                       pop      esi
00487009  c3                       ret      
0048700A  8b4738                   mov      eax, dword ptr [edi + 0x38]
0048700D  85c0                     test     eax, eax
0048700F  7c1b                     jl       0x48702c
00487011  3b0538eda800             cmp      eax, dword ptr [0xa8ed38]
00487017  7d13                     jge      0x48702c
00487019  8b0d2ceda800             mov      ecx, dword ptr [0xa8ed2c]
0048701F  8b1481                   mov      edx, dword ptr [ecx + eax*4]
00487022  8a8205030000             mov      al, byte ptr [edx + 0x305]
00487028  84c0                     test     al, al
0048702A  7475                     je       0x4870a1
0048702C  8a871c010000             mov      al, byte ptr [edi + 0x11c]
00487032  84c0                     test     al, al
00487034  756b                     jne      0x4870a1
00487036  8b8740010000             mov      eax, dword ptr [edi + 0x140]
0048703C  f6c405                   test     ah, 5
0048703F  7560                     jne      0x4870a1
00487041  a0a0e9a800               mov      al, byte ptr [0xa8e9a0]
00487046  84c0                     test     al, al
00487048  7452                     je       0x48709c
0048704A  8bb7e4000000             mov      esi, dword ptr [edi + 0xe4]
00487050  85f6                     test     esi, esi
00487052  7419                     je       0x48706d
00487054  8b06                     mov      eax, dword ptr [esi]
00487056  8bce                     mov      ecx, esi
00487058  ff502c                   call     dword ptr [eax + 0x2c]
0048705B  83f806                   cmp      eax, 6
0048705E  7409                     je       0x487069
00487060  8b7630                   mov      esi, dword ptr [esi + 0x30]
00487063  85f6                     test     esi, esi
00487065  75ed                     jne      0x487054
00487067  eb04                     jmp      0x48706d
00487069  85f6                     test     esi, esi
0048706B  7534                     jne      0x4870a1
0048706D  a0a0e9a800               mov      al, byte ptr [0xa8e9a0]
00487072  84c0                     test     al, al
00487074  7426                     je       0x48709c
00487076  8bb7e4000000             mov      esi, dword ptr [edi + 0xe4]
0048707C  85f6                     test     esi, esi
0048707E  741c                     je       0x48709c
00487080  8b16                     mov      edx, dword ptr [esi]
00487082  8bce                     mov      ecx, esi
00487084  ff522c                   call     dword ptr [edx + 0x2c]
00487087  83f824                   cmp      eax, 0x24
0048708A  740c                     je       0x487098
0048708C  8b7630                   mov      esi, dword ptr [esi + 0x30]
0048708F  85f6                     test     esi, esi
00487091  75ed                     jne      0x487080
00487093  5f                       pop      edi
00487094  b001                     mov      al, 1
00487096  5e                       pop      esi
00487097  c3                       ret      
00487098  85f6                     test     esi, esi
0048709A  7505                     jne      0x4870a1
0048709C  5f                       pop      edi
0048709D  b001                     mov      al, 1
0048709F  5e                       pop      esi
004870A0  c3                       ret      
004870A1  5f                       pop      edi
004870A2  32c0                     xor      al, al
004870A4  5e                       pop      esi
004870A5  c3                       ret      
004870A6  90                       nop      
004870A7  90                       nop      
004870A8  90                       nop      
004870A9  90                       nop      
004870AA  90                       nop      
004870AB  90                       nop      
004870AC  90                       nop      
004870AD  90                       nop      
004870AE  90                       nop      
004870AF  90                       nop      
004870B0  8bc1                     mov      eax, ecx
004870B2  ba01000000               mov      edx, 1
004870B7  8b4c2404                 mov      ecx, dword ptr [esp + 4]
004870BB  8b4078                   mov      eax, dword ptr [eax + 0x78]
004870BE  d3e2                     shl      edx, cl
004870C0  23c2                     and      eax, edx
004870C2  f7d8                     neg      eax
004870C4  1bc0                     sbb      eax, eax
004870C6  f7d8                     neg      eax
004870C8  c20400                   ret      4
004870CB  90                       nop      
004870CC  90                       nop      
004870CD  90                       nop      
004870CE  90                       nop      
004870CF  90                       nop      
004870D0  e92bdf8000               jmp      0xc95000
004870D5  90                       nop      
004870D6  663944517c               cmp      word ptr [ecx + edx*2 + 0x7c], ax
004870DB  0f9fc0                   setg     al
004870DE  c20400                   ret      4
004870E1  90                       nop      
004870E2  90                       nop      
004870E3  90                       nop      
004870E4  90                       nop      
004870E5  90                       nop      
004870E6  90                       nop      
004870E7  90                       nop      
004870E8  90                       nop      
004870E9  90                       nop      
004870EA  90                       nop      
004870EB  90                       nop      
004870EC  90                       nop      
004870ED  90                       nop      
004870EE  90                       nop      
004870EF  90                       nop      
004870F0  8b542404                 mov      edx, dword ptr [esp + 4]
004870F4  33c0                     xor      eax, eax
004870F6  66398451ac000000         cmp      word ptr [ecx + edx*2 + 0xac], ax
004870FE  0f9fc0                   setg     al
00487101  c20400                   ret      4
00487104  90                       nop      
00487105  90                       nop      
00487106  90                       nop      
00487107  90                       nop      
00487108  90                       nop      
00487109  90                       nop      
0048710A  90                       nop      
0048710B  90                       nop      
0048710C  90                       nop      
0048710D  90                       nop      
0048710E  90                       nop      
0048710F  90                       nop      
00487110  8bc1                     mov      eax, ecx
00487112  ba01000000               mov      edx, 1
00487117  8b4c2404                 mov      ecx, dword ptr [esp + 4]
0048711B  d3e2                     shl      edx, cl
0048711D  095078                   or       dword ptr [eax + 0x78], edx
00487120  c20400                   ret      4
00487123  90                       nop      
00487124  90                       nop      
00487125  90                       nop      
00487126  90                       nop      
00487127  90                       nop      
00487128  90                       nop      
00487129  90                       nop      
0048712A  90                       nop      
0048712B  90                       nop      
0048712C  90                       nop      
0048712D  90                       nop      
0048712E  90                       nop      
0048712F  90                       nop      
00487130  8bc1                     mov      eax, ecx
00487132  ba01000000               mov      edx, 1
00487137  8b4c2404                 mov      ecx, dword ptr [esp + 4]
0048713B  d3e2                     shl      edx, cl
0048713D  8b4878                   mov      ecx, dword ptr [eax + 0x78]
00487140  f7d2                     not      edx
00487142  23ca                     and      ecx, edx
00487144  894878                   mov      dword ptr [eax + 0x78], ecx
00487147  c20400                   ret      4
0048714A  90                       nop      
0048714B  90                       nop      
0048714C  90                       nop      
0048714D  90                       nop      
0048714E  90                       nop      
0048714F  90                       nop      
00487150  8b442404                 mov      eax, dword ptr [esp + 4]
00487154  66ff44417c               inc      word ptr [ecx + eax*2 + 0x7c]
00487159  c20400                   ret      4
0048715C  90                       nop      
0048715D  90                       nop      
0048715E  90                       nop      
0048715F  90                       nop      
00487160  8b442404                 mov      eax, dword ptr [esp + 4]
00487164  66ff4c417c               dec      word ptr [ecx + eax*2 + 0x7c]
00487169  c20400                   ret      4
0048716C  90                       nop      
0048716D  90                       nop      
0048716E  90                       nop      
0048716F  90                       nop      
00487170  8b442404                 mov      eax, dword ptr [esp + 4]
00487174  66ff8441ac000000         inc      word ptr [ecx + eax*2 + 0xac]
0048717C  c20400                   ret      4
0048717F  90                       nop      
00487180  8b442404                 mov      eax, dword ptr [esp + 4]
00487184  66ff8c41ac000000         dec      word ptr [ecx + eax*2 + 0xac]
0048718C  c20400                   ret      4
0048718F  90                       nop      
00487190  81ec84000000             sub      esp, 0x84
00487196  a1ecf4b000               mov      eax, dword ptr [0xb0f4ec]
0048719B  53                       push     ebx
0048719C  8b9c2490000000           mov      ebx, dword ptr [esp + 0x90]
004871A3  55                       push     ebp
004871A4  8bac2490000000           mov      ebp, dword ptr [esp + 0x90]
004871AB  56                       push     esi
004871AC  57                       push     edi
004871AD  8bf1                     mov      esi, ecx
004871AF  8b3ca8                   mov      edi, dword ptr [eax + ebp*4]
004871B2  897c2454                 mov      dword ptr [esp + 0x54], edi
004871B6  3b9fe4000000             cmp      ebx, dword ptr [edi + 0xe4]
004871BC  0f8d5c040000             jge      0x48761e
004871C2  57                       push     edi
004871C3  e818c7ffff               call     0x4838e0
004871C8  84c0                     test     al, al
004871CA  0f84ac010000             je       0x48737c
004871D0  8a861c010000             mov      al, byte ptr [esi + 0x11c]
004871D6  68b0000000               push     0xb0
004871DB  84c0                     test     al, al
004871DD  7462                     je       0x487241
004871DF  e8331c3400               call     0x7c8e17
004871E4  8be8                     mov      ebp, eax
004871E6  83c404                   add      esp, 4
004871E9  85ed                     test     ebp, ebp
004871EB  0f84a0000000             je       0x487291
004871F1  8b4e24                   mov      ecx, dword ptr [esi + 0x24]
004871F4  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
004871FA  894c2410                 mov      dword ptr [esp + 0x10], ecx
004871FE  6a01                     push     1
00487200  6a00                     push     0
00487202  8d8a18020000             lea      ecx, [edx + 0x218]
00487208  e8d3551d00               call     0x65c7e0
0048720D  8b97e0000000             mov      edx, dword ptr [edi + 0xe0]
00487213  8d4c2410                 lea      ecx, [esp + 0x10]
00487217  6aff                     push     -1
00487219  51                       push     ecx
0048721A  8b9294020000             mov      edx, dword ptr [edx + 0x294]
00487220  33c9                     xor      ecx, ecx
00487222  8a8e1c010000             mov      cl, byte ptr [esi + 0x11c]
00487228  8d0c4a                   lea      ecx, [edx + ecx*2]
0048722B  8b97e8000000             mov      edx, dword ptr [edi + 0xe8]
00487231  03ca                     add      ecx, edx
00487233  8b15843da800             mov      edx, dword ptr [0xa83d84]
00487239  03c8                     add      ecx, eax
0048723B  8b448af8                 mov      eax, dword ptr [edx + ecx*4 - 8]
0048723F  eb48                     jmp      0x487289
00487241  e8d11b3400               call     0x7c8e17
00487246  8be8                     mov      ebp, eax
00487248  83c404                   add      esp, 4
0048724B  85ed                     test     ebp, ebp
0048724D  7442                     je       0x487291
0048724F  8b4e24                   mov      ecx, dword ptr [esi + 0x24]
00487252  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
00487258  894c2410                 mov      dword ptr [esp + 0x10], ecx
0048725C  6a0b                     push     0xb
0048725E  6a00                     push     0
00487260  8d8a18020000             lea      ecx, [edx + 0x218]
00487266  e875551d00               call     0x65c7e0
0048726B  8b97e0000000             mov      edx, dword ptr [edi + 0xe0]
00487271  8d4c2410                 lea      ecx, [esp + 0x10]
00487275  6aff                     push     -1
00487277  51                       push     ecx
00487278  8b8a94020000             mov      ecx, dword ptr [edx + 0x294]
0048727E  8b15843da800             mov      edx, dword ptr [0xa83d84]
00487284  03c8                     add      ecx, eax
00487286  8b048a                   mov      eax, dword ptr [edx + ecx*4]
00487289  50                       push     eax
0048728A  8bcd                     mov      ecx, ebp
0048728C  e8ef501700               call     0x5fc380
00487291  8d6e24                   lea      ebp, [esi + 0x24]
00487294  8bcf                     mov      ecx, edi
00487296  55                       push     ebp
00487297  e804c32900               call     0x7235a0
0048729C  8d4c2444                 lea      ecx, [esp + 0x44]
004872A0  889e1e010000             mov      byte ptr [esi + 0x11e], bl
004872A6  51                       push     ecx
004872A7  8bce                     mov      ecx, esi
004872A9  e8328bffff               call     0x47fde0
004872AE  8d542454                 lea      edx, [esp + 0x54]
004872B2  50                       push     eax
004872B3  52                       push     edx
004872B4  8bce                     mov      ecx, esi
004872B6  e8d588ffff               call     0x47fb90
004872BB  50                       push     eax
004872BC  8d44243c                 lea      eax, [esp + 0x3c]
004872C0  50                       push     eax
004872C1  8bce                     mov      ecx, esi
004872C3  e8b88cffff               call     0x47ff80
004872C8  8bd0                     mov      edx, eax
004872CA  8d4c242c                 lea      ecx, [esp + 0x2c]
004872CE  e86d0c0000               call     0x487f40
004872D3  8bd0                     mov      edx, eax
004872D5  8d4c2468                 lea      ecx, [esp + 0x68]
004872D9  e8620c0000               call     0x487f40
004872DE  8bc8                     mov      ecx, eax
004872E0  8b35a46f8800             mov      esi, dword ptr [0x886fa4]
004872E6  6a00                     push     0
004872E8  8b11                     mov      edx, dword ptr [ecx]
004872EA  89542418                 mov      dword ptr [esp + 0x18], edx
004872EE  8b15a06f8800             mov      edx, dword ptr [0x886fa0]
004872F4  8b4104                   mov      eax, dword ptr [ecx + 4]
004872F7  8944241c                 mov      dword ptr [esp + 0x1c], eax
004872FB  8b4108                   mov      eax, dword ptr [ecx + 8]
