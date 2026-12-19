# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
0055D000  c802a800                 enter    -0x57fe, 0
0055D004  800000                   add      byte ptr [eax], 0
0055D007  007d4f                   add      byte ptr [ebp + 0x4f], bh
0055D00A  8b0dd002a800             mov      ecx, dword ptr [0xa802d0]
0055D010  57                       push     edi
0055D011  8bf0                     mov      esi, eax
0055D013  8d14c9                   lea      edx, [ecx + ecx*8]
0055D016  8d0c91                   lea      ecx, [ecx + edx*4]
0055D019  8dbc49d402a800           lea      edi, [ecx + ecx*2 + 0xa802d4]
0055D020  b91b000000               mov      ecx, 0x1b
0055D025  f3a5                     rep movsd dword ptr es:[edi], dword ptr [esi]
0055D027  66a5                     movsw    word ptr es:[edi], word ptr [esi]
0055D029  a4                       movsb    byte ptr es:[edi], byte ptr [esi]
0055D02A  ff1530157e00             call     dword ptr [0x7e1530]
0055D030  8b0dd002a800             mov      ecx, dword ptr [0xa802d0]
0055D036  5f                       pop      edi
0055D037  89048d543aa800           mov      dword ptr [ecx*4 + 0xa83a54], eax
0055D03E  8b15d002a800             mov      edx, dword ptr [0xa802d0]
0055D044  a1c802a800               mov      eax, dword ptr [0xa802c8]
0055D049  42                       inc      edx
0055D04A  83e27f                   and      edx, 0x7f
0055D04D  40                       inc      eax
0055D04E  8915d002a800             mov      dword ptr [0xa802d0], edx
0055D054  a3c802a800               mov      dword ptr [0xa802c8], eax
0055D059  a0493da800               mov      al, byte ptr [0xa83d49]
0055D05E  33db                     xor      ebx, ebx
0055D060  3ac3                     cmp      al, bl
0055D062  751c                     jne      0x55d080
0055D064  381dd0eca800             cmp      byte ptr [0xa8ecd0], bl
0055D06A  7514                     jne      0x55d080
0055D06C  381dc0418b00             cmp      byte ptr [0x8b41c0], bl
0055D072  750c                     jne      0x55d080
0055D074  381d483da800             cmp      byte ptr [0xa83d48], bl
0055D07A  0f84c7020000             je       0x55d347
0055D080  e9abe86c00               jmp      0xc2b930
0055D085  90                       nop      
0055D086  e8b5711200               call     0x684240
0055D08B  a0493da800               mov      al, byte ptr [0xa83d49]
0055D090  3ac3                     cmp      al, bl
0055D092  750c                     jne      0x55d0a0
0055D094  381dd0eca800             cmp      byte ptr [0xa8ecd0], bl
0055D09A  0f846c010000             je       0x55d20c
0055D0A0  8b0d68738800             mov      ecx, dword ptr [0x887368]
0055D0A6  3bcb                     cmp      ecx, ebx
0055D0A8  740b                     je       0x55d0b5
0055D0AA  53                       push     ebx
0055D0AB  e8f0701c00               call     0x7241a0
0055D0B0  a0493da800               mov      al, byte ptr [0xa83d49]
0055D0B5  3ac3                     cmp      al, bl
0055D0B7  750c                     jne      0x55d0c5
0055D0B9  381dd0eca800             cmp      byte ptr [0xa8ecd0], bl
0055D0BF  0f8447010000             je       0x55d20c
0055D0C5  8b0d3cb2a800             mov      ecx, dword ptr [0xa8b23c]
0055D0CB  8b1538b2a800             mov      edx, dword ptr [0xa8b238]
0055D0D1  3bcb                     cmp      ecx, ebx
0055D0D3  741e                     je       0x55d0f3
0055D0D5  83fa03                   cmp      edx, 3
0055D0D8  7405                     je       0x55d0df
0055D0DA  83fa04                   cmp      edx, 4
0055D0DD  7514                     jne      0x55d0f3
0055D0DF  8b11                     mov      edx, dword ptr [ecx]
0055D0E1  50                       push     eax
0055D0E2  ff92a0000000             call     dword ptr [edx + 0xa0]
0055D0E8  a0493da800               mov      al, byte ptr [0xa83d49]
0055D0ED  8b1538b2a800             mov      edx, dword ptr [0xa8b238]
0055D0F3  3ac3                     cmp      al, bl
0055D0F5  0f8482000000             je       0x55d17d
0055D0FB  83fa04                   cmp      edx, 4
0055D0FE  7523                     jne      0x55d123
0055D100  381d00f9a800             cmp      byte ptr [0xa8f900], bl
0055D106  751b                     jne      0x55d123
0055D108  391dc479b700             cmp      dword ptr [0xb779c4], ebx
0055D10E  7407                     je       0x55d117
0055D110  c605c1b8a80001           mov      byte ptr [0xa8b8c1], 1
0055D117  e804b71600               call     0x6c8820
0055D11C  32c9                     xor      cl, cl
0055D11E  e82d9e1600               call     0x6c6f50
0055D123  881dd0eca800             mov      byte ptr [0xa8ecd0], bl
0055D129  881d493da800             mov      byte ptr [0xa83d49], bl
0055D12F  881dc0418b00             mov      byte ptr [0x8b41c0], bl
0055D135  881d483da800             mov      byte ptr [0xa83d48], bl
0055D13B  e8700e1d00               call     0x72dfb0
0055D140  b938b2a800               mov      ecx, 0xa8b238
0055D145  e8f6e91300               call     0x69bb40
0055D14A  e821851200               call     0x685670
0055D14F  b938b2a800               mov      ecx, 0xa8b238
0055D154  e857e91300               call     0x69bab0
0055D159  8b0d68738800             mov      ecx, dword ptr [0x887368]
0055D15F  881d58cdab00             mov      byte ptr [0xabcd58], bl
0055D165  3bcb                     cmp      ecx, ebx
0055D167  0f84d4010000             je       0x55d341
0055D16D  a080eba800               mov      al, byte ptr [0xa8eb80]
0055D172  50                       push     eax
0055D173  e828701c00               call     0x7241a0
0055D178  e9c4010000               jmp      0x55d341
0055D17D  381dd0eca800             cmp      byte ptr [0xa8ecd0], bl
0055D183  0f8483000000             je       0x55d20c
0055D189  83fa04                   cmp      edx, 4
0055D18C  7523                     jne      0x55d1b1
0055D18E  381d00f9a800             cmp      byte ptr [0xa8f900], bl
0055D194  751b                     jne      0x55d1b1
0055D196  391dc479b700             cmp      dword ptr [0xb779c4], ebx
0055D19C  7407                     je       0x55d1a5
0055D19E  c605c1b8a80001           mov      byte ptr [0xa8b8c1], 1
0055D1A5  e876b61600               call     0x6c8820
0055D1AA  32c9                     xor      cl, cl
0055D1AC  e89f9d1600               call     0x6c6f50
0055D1B1  881d493da800             mov      byte ptr [0xa83d49], bl
0055D1B7  881dd0eca800             mov      byte ptr [0xa8ecd0], bl
0055D1BD  881dc0418b00             mov      byte ptr [0x8b41c0], bl
0055D1C3  881d483da800             mov      byte ptr [0xa83d48], bl
0055D1C9  e8e20d1d00               call     0x72dfb0
0055D1CE  b938b2a800               mov      ecx, 0xa8b238
0055D1D3  e868e91300               call     0x69bb40
0055D1D8  e8e38b1200               call     0x685dc0
0055D1DD  b938b2a800               mov      ecx, 0xa8b238
0055D1E2  e8c9e81300               call     0x69bab0
0055D1E7  8b0d68738800             mov      ecx, dword ptr [0x887368]
0055D1ED  881d58cdab00             mov      byte ptr [0xabcd58], bl
0055D1F3  3bcb                     cmp      ecx, ebx
0055D1F5  0f8446010000             je       0x55d341
0055D1FB  8a1580eba800             mov      dl, byte ptr [0xa8eb80]
0055D201  52                       push     edx
0055D202  e8996f1c00               call     0x7241a0
0055D207  e935010000               jmp      0x55d341
0055D20C  381dc0418b00             cmp      byte ptr [0x8b41c0], bl
0055D212  743c                     je       0x55d250
0055D214  b938b2a800               mov      ecx, 0xa8b238
0055D219  881d493da800             mov      byte ptr [0xa83d49], bl
0055D21F  881dd0eca800             mov      byte ptr [0xa8ecd0], bl
0055D225  881dc0418b00             mov      byte ptr [0x8b41c0], bl
0055D22B  881d483da800             mov      byte ptr [0xa83d48], bl
0055D231  e80ae91300               call     0x69bb40
0055D236  e8a5911200               call     0x6863e0
0055D23B  b938b2a800               mov      ecx, 0xa8b238
0055D240  e86be81300               call     0x69bab0
0055D245  881d58cdab00             mov      byte ptr [0xabcd58], bl
0055D24B  e9f1000000               jmp      0x55d341
0055D250  381d483da800             cmp      byte ptr [0xa83d48], bl
0055D256  0f84e5000000             je       0x55d341
0055D25C  881d493da800             mov      byte ptr [0xa83d49], bl
0055D262  881dd0eca800             mov      byte ptr [0xa8ecd0], bl
0055D268  881dc0418b00             mov      byte ptr [0x8b41c0], bl
0055D26E  881d483da800             mov      byte ptr [0xa83d48], bl
0055D274  e8370d1d00               call     0x72dfb0
0055D279  b938b2a800               mov      ecx, 0xa8b238
0055D27E  e8bde81300               call     0x69bb40
0055D283  e8e8921200               call     0x686570
0055D288  b938b2a800               mov      ecx, 0xa8b238
0055D28D  e81ee81300               call     0x69bab0
0055D292  881d58cdab00             mov      byte ptr [0xabcd58], bl
0055D298  6844a08200               push     0x82a044
0055D29D  e83e96eaff               call     0x4068e0
0055D2A2  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055D2A7  83c404                   add      esp, 4
0055D2AA  83f804                   cmp      eax, 4
0055D2AD  0f858e000000             jne      0x55d341
0055D2B3  391d28768800             cmp      dword ptr [0x887628], ebx
0055D2B9  0f8482000000             je       0x55d341
0055D2BF  381da0dba800             cmp      byte ptr [0xa8dba0], bl
0055D2C5  747a                     je       0x55d341
0055D2C7  391d0ceaa800             cmp      dword ptr [0xa8ea0c], ebx
0055D2CD  745a                     je       0x55d329
0055D2CF  b9d052b000               mov      ecx, 0xb052d0
0055D2D4  e857721000               call     0x664530
0055D2D9  8d4c240c                 lea      ecx, [esp + 0xc]
0055D2DD  e85eb91600               call     0x6c8c40
0055D2E2  bee0010000               mov      esi, 0x1e0
0055D2E7  89442408                 mov      dword ptr [esp + 8], eax
0055D2EB  89742410                 mov      dword ptr [esp + 0x10], esi
0055D2EF  eb04                     jmp      0x55d2f5
0055D2F1  8b742410                 mov      esi, dword ptr [esp + 0x10]
0055D2F5  837c2408ff               cmp      dword ptr [esp + 8], -1
0055D2FA  7413                     je       0x55d30f
0055D2FC  8d4c240c                 lea      ecx, [esp + 0xc]
0055D300  e83bb91600               call     0x6c8c40
0055D305  2b442408                 sub      eax, dword ptr [esp + 8]
0055D309  3bc6                     cmp      eax, esi
0055D30B  7d1c                     jge      0x55d329
0055D30D  2bf0                     sub      esi, eax
0055D30F  3bf3                     cmp      esi, ebx
0055D311  7416                     je       0x55d329
0055D313  e868fdf2ff               call     0x48d080
0055D318  b9d052b000               mov      ecx, 0xb052d0
0055D31D  53                       push     ebx
0055D31E  6a0a                     push     0xa
0055D320  e8eb721000               call     0x664610
0055D325  84c0                     test     al, al
0055D327  74c8                     je       0x55d2f1
0055D329  8b0d3cb2a800             mov      ecx, dword ptr [0xa8b23c]
0055D32F  3bcb                     cmp      ecx, ebx
0055D331  7409                     je       0x55d33c
0055D333  8b01                     mov      eax, dword ptr [ecx]
0055D335  ff5008                   call     dword ptr [eax + 8]
0055D338  84c0                     test     al, al
0055D33A  7505                     jne      0x55d341
0055D33C  e85f500f00               call     0x6523a0
0055D341  ff0db4daa800             dec      dword ptr [0xa8dab4]
0055D347  8a0da0e9a800             mov      cl, byte ptr [0xa8e9a0]
0055D34D  33c0                     xor      eax, eax
0055D34F  3acb                     cmp      cl, bl
0055D351  5e                       pop      esi
0055D352  0f94c0                   sete     al
0055D355  5b                       pop      ebx
0055D356  83c47c                   add      esp, 0x7c
0055D359  c3                       ret      
0055D35A  90                       nop      
0055D35B  90                       nop      
0055D35C  90                       nop      
0055D35D  90                       nop      
0055D35E  90                       nop      
0055D35F  90                       nop      
0055D360  a0a0e9a800               mov      al, byte ptr [0xa8e9a0]
0055D365  81ecb4010000             sub      esp, 0x1b4
0055D36B  84c0                     test     al, al
0055D36D  53                       push     ebx
0055D36E  55                       push     ebp
0055D36F  56                       push     esi
0055D370  57                       push     edi
0055D371  0f84580b0000             je       0x55decf
0055D377  a080eda800               mov      al, byte ptr [0xa8ed80]
0055D37C  c60558cdab0001           mov      byte ptr [0xabcd58], 1
0055D383  84c0                     test     al, al
0055D385  7534                     jne      0x55d3bb
0055D387  8b35f0117e00             mov      esi, dword ptr [0x7e11f0]
0055D38D  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055D392  85c0                     test     eax, eax
0055D394  7405                     je       0x55d39b
0055D396  83f805                   cmp      eax, 5
0055D399  7517                     jne      0x55d3b2
0055D39B  68f4010000               push     0x1f4
0055D3A0  ffd6                     call     esi
0055D3A2  e8a9790700               call     0x5d4d50
0055D3A7  a080eda800               mov      al, byte ptr [0xa8ed80]
0055D3AC  84c0                     test     al, al
0055D3AE  74dd                     je       0x55d38d
0055D3B0  eb09                     jmp      0x55d3bb
0055D3B2  6a0a                     push     0xa
0055D3B4  ffd6                     call     esi
0055D3B6  e895790700               call     0x5d4d50
0055D3BB  a184eda800               mov      eax, dword ptr [0xa8ed84]
0055D3C0  8b0de4e2a800             mov      ecx, dword ptr [0xa8e2e4]
0055D3C6  3bc1                     cmp      eax, ecx
0055D3C8  7c0a                     jl       0x55d3d4
0055D3CA  b938b2a800               mov      ecx, 0xa8b238
0055D3CF  e82ccf1300               call     0x69a300
0055D3D4  ff1530157e00             call     dword ptr [0x7e1530]
0055D3DA  a35cb5a800               mov      dword ptr [0xa8b55c], eax
0055D3DF  a108e3a800               mov      eax, dword ptr [0xa8e308]
0055D3E4  85c0                     test     eax, eax
0055D3E6  7407                     je       0x55d3ef
0055D3E8  c60572eda80001           mov      byte ptr [0xa8ed72], 1
0055D3EF  803d78e3a80001           cmp      byte ptr [0xa8e378], 1
0055D3F6  7548                     jne      0x55d440
0055D3F8  e8039ceaff               call     0x407000
0055D3FD  85c0                     test     eax, eax
0055D3FF  743f                     je       0x55d440
0055D401  a1143da800               mov      eax, dword ptr [0xa83d14]
0055D406  83f8ff                   cmp      eax, -1
0055D409  7505                     jne      0x55d410
0055D40B  a1183da800               mov      eax, dword ptr [0xa83d18]
0055D410  8a0da5eba800             mov      cl, byte ptr [0xa8eba5]
0055D416  84c9                     test     cl, cl
0055D418  7409                     je       0x55d423
0055D41A  83f8ff                   cmp      eax, -1
0055D41D  7521                     jne      0x55d440
0055D41F  6afe                     push     -2
0055D421  eb13                     jmp      0x55d436
0055D423  83f8fd                   cmp      eax, -3
0055D426  7418                     je       0x55d440
0055D428  6a01                     push     1
0055D42A  b9103da800               mov      ecx, 0xa83d10
0055D42F  e86c3a1c00               call     0x720ea0
0055D434  6afd                     push     -3
0055D436  b9103da800               mov      ecx, 0xa83d10
0055D43B  e8e0361c00               call     0x720b20
0055D440  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055D445  85c0                     test     eax, eax
0055D447  0f841a030000             je       0x55d767
0055D44D  83f805                   cmp      eax, 5
0055D450  0f8448030000             je       0x55d79e
0055D456  833d4cb2a80002           cmp      dword ptr [0xa8b24c], 2
0055D45D  0f853b030000             jne      0x55d79e
0055D463  f605f8d5a80002           test     byte ptr [0xa8d5f8], 2
0055D46A  7425                     je       0x55d491
0055D46C  8d4c2414                 lea      ecx, [esp + 0x14]
0055D470  e8cbb71600               call     0x6c8c40
0055D475  8b542414                 mov      edx, dword ptr [esp + 0x14]
0055D479  33c9                     xor      ecx, ecx
0055D47B  a348738800               mov      dword ptr [0x887348], eax
0055D480  89154c738800             mov      dword ptr [0x88734c], edx
0055D486  890d50738800             mov      dword ptr [0x887350], ecx
0055D48C  e931030000               jmp      0x55d7c2
0055D491  8b0d58b5a800             mov      ecx, dword ptr [0xa8b558]
0055D497  85c9                     test     ecx, ecx
0055D499  7560                     jne      0x55d4fb
0055D49B  8d4c2414                 lea      ecx, [esp + 0x14]
0055D49F  e89cb71600               call     0x6c8c40
0055D4A4  b902000000               mov      ecx, 2
0055D4A9  a348738800               mov      dword ptr [0x887348], eax
0055D4AE  8b442414                 mov      eax, dword ptr [esp + 0x14]
0055D4B2  890d50738800             mov      dword ptr [0x887350], ecx
0055D4B8  8d4c2414                 lea      ecx, [esp + 0x14]
0055D4BC  a34c738800               mov      dword ptr [0x88734c], eax
0055D4C1  e8ca830700               call     0x5d5890
0055D4C6  8d4c2414                 lea      ecx, [esp + 0x14]
0055D4CA  89442410                 mov      dword ptr [esp + 0x10], eax
0055D4CE  e89d830700               call     0x5d5870
0055D4D3  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0055D4D7  8b542414                 mov      edx, dword ptr [esp + 0x14]
0055D4DB  b821000000               mov      eax, 0x21
0055D4E0  890d28738800             mov      dword ptr [0x887328], ecx
0055D4E6  89442418                 mov      dword ptr [esp + 0x18], eax
0055D4EA  89152c738800             mov      dword ptr [0x88732c], edx
0055D4F0  a330738800               mov      dword ptr [0x887330], eax
0055D4F5  8d4c2414                 lea      ecx, [esp + 0x14]
0055D4F9  eb6d                     jmp      0x55d568
0055D4FB  b83c000000               mov      eax, 0x3c
0055D500  99                       cdq      
0055D501  f7f9                     idiv     ecx
0055D503  8d4c2414                 lea      ecx, [esp + 0x14]
0055D507  8bf0                     mov      esi, eax
0055D509  e832b71600               call     0x6c8c40
0055D50E  a348738800               mov      dword ptr [0x887348], eax
0055D513  8b442414                 mov      eax, dword ptr [esp + 0x14]
0055D517  a34c738800               mov      dword ptr [0x88734c], eax
0055D51C  b8e8030000               mov      eax, 0x3e8
0055D521  99                       cdq      
0055D522  f73d58b5a800             idiv     dword ptr [0xa8b558]
0055D528  893550738800             mov      dword ptr [0x887350], esi
0055D52E  8d4c2414                 lea      ecx, [esp + 0x14]
0055D532  8bf0                     mov      esi, eax
0055D534  e857830700               call     0x5d5890
0055D539  8d4c2414                 lea      ecx, [esp + 0x14]
0055D53D  89442410                 mov      dword ptr [esp + 0x10], eax
0055D541  e82a830700               call     0x5d5870
0055D546  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0055D54A  8b542414                 mov      edx, dword ptr [esp + 0x14]
0055D54E  890d28738800             mov      dword ptr [0x887328], ecx
0055D554  89742418                 mov      dword ptr [esp + 0x18], esi
0055D558  89152c738800             mov      dword ptr [0x88732c], edx
0055D55E  893530738800             mov      dword ptr [0x887330], esi
0055D564  8d4c2414                 lea      ecx, [esp + 0x14]
0055D568  e813830700               call     0x5d5880
0055D56D  a128738800               mov      eax, dword ptr [0x887328]
0055D572  8b3530738800             mov      esi, dword ptr [0x887330]
0055D578  83f8ff                   cmp      eax, -1
0055D57B  741a                     je       0x55d597
0055D57D  b92c738800               mov      ecx, 0x88732c
0055D582  e809830700               call     0x5d5890
0055D587  2b0528738800             sub      eax, dword ptr [0x887328]
0055D58D  3bc6                     cmp      eax, esi
0055D58F  7d04                     jge      0x55d595
0055D591  2bf0                     sub      esi, eax
0055D593  eb02                     jmp      0x55d597
0055D595  33f6                     xor      esi, esi
0055D597  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055D59C  8b1d50b5a800             mov      ebx, dword ptr [0xa8b550]
0055D5A2  33ed                     xor      ebp, ebp
0055D5A4  83f804                   cmp      eax, 4
0055D5A7  893504ceab00             mov      dword ptr [0xabce04], esi
0055D5AD  0f850f020000             jne      0x55d7c2
0055D5B3  83fb1e                   cmp      ebx, 0x1e
0055D5B6  0f8ebc020000             jle      0x55d878
0055D5BC  b9c0e9a800               mov      ecx, 0xa8e9c0
0055D5C1  33f6                     xor      esi, esi
0055D5C3  e8c839feff               call     0x540f90
0055D5C8  85c0                     test     eax, eax
0055D5CA  0f8ef2010000             jle      0x55d7c2
0055D5D0  bf7cdba800               mov      edi, 0xa8db7c
0055D5D5  8b07                     mov      eax, dword ptr [edi]
0055D5D7  3be8                     cmp      ebp, eax
0055D5D9  7f02                     jg       0x55d5dd
0055D5DB  8be8                     mov      ebp, eax
0055D5DD  b9c0e9a800               mov      ecx, 0xa8e9c0
0055D5E2  46                       inc      esi
0055D5E3  83c704                   add      edi, 4
0055D5E6  e8a539feff               call     0x540f90
0055D5EB  3bf0                     cmp      esi, eax
0055D5ED  7ce6                     jl       0x55d5d5
0055D5EF  85ed                     test     ebp, ebp
0055D5F1  0f84cb010000             je       0x55d7c2
0055D5F7  8bc3                     mov      eax, ebx
0055D5F9  99                       cdq      
0055D5FA  83e203                   and      edx, 3
0055D5FD  03c2                     add      eax, edx
0055D5FF  c1f802                   sar      eax, 2
0055D602  3be8                     cmp      ebp, eax
0055D604  7c6d                     jl       0x55d673
0055D606  a128738800               mov      eax, dword ptr [0x887328]
0055D60B  8b3530738800             mov      esi, dword ptr [0x887330]
0055D611  83cfff                   or       edi, 0xffffffff
0055D614  3bc7                     cmp      eax, edi
0055D616  741a                     je       0x55d632
0055D618  b92c738800               mov      ecx, 0x88732c
0055D61D  e86e820700               call     0x5d5890
0055D622  2b0528738800             sub      eax, dword ptr [0x887328]
0055D628  3bc6                     cmp      eax, esi
0055D62A  7d04                     jge      0x55d630
0055D62C  2bf0                     sub      esi, eax
0055D62E  eb02                     jmp      0x55d632
0055D630  33f6                     xor      esi, esi
0055D632  8d4c2414                 lea      ecx, [esp + 0x14]
0055D636  e855820700               call     0x5d5890
0055D63B  8d4c2414                 lea      ecx, [esp + 0x14]
0055D63F  89442410                 mov      dword ptr [esp + 0x10], eax
0055D643  e828820700               call     0x5d5870
0055D648  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0055D64C  8b542414                 mov      edx, dword ptr [esp + 0x14]
0055D650  8d460a                   lea      eax, [esi + 0xa]
0055D653  890d28738800             mov      dword ptr [0x887328], ecx
0055D659  8d4c2414                 lea      ecx, [esp + 0x14]
0055D65D  89442418                 mov      dword ptr [esp + 0x18], eax
0055D661  89152c738800             mov      dword ptr [0x88732c], edx
0055D667  a330738800               mov      dword ptr [0x887330], eax
0055D66C  e80f820700               call     0x5d5880
0055D671  eb03                     jmp      0x55d676
0055D673  83cfff                   or       edi, 0xffffffff
0055D676  8bc3                     mov      eax, ebx
0055D678  99                       cdq      
0055D679  2bc2                     sub      eax, edx
0055D67B  d1f8                     sar      eax, 1
0055D67D  3be8                     cmp      ebp, eax
0055D67F  7c68                     jl       0x55d6e9
0055D681  a128738800               mov      eax, dword ptr [0x887328]
0055D686  8b3530738800             mov      esi, dword ptr [0x887330]
0055D68C  3bc7                     cmp      eax, edi
0055D68E  741a                     je       0x55d6aa
0055D690  b92c738800               mov      ecx, 0x88732c
0055D695  e8f6810700               call     0x5d5890
0055D69A  2b0528738800             sub      eax, dword ptr [0x887328]
0055D6A0  3bc6                     cmp      eax, esi
0055D6A2  7d04                     jge      0x55d6a8
0055D6A4  2bf0                     sub      esi, eax
0055D6A6  eb02                     jmp      0x55d6aa
0055D6A8  33f6                     xor      esi, esi
0055D6AA  8d4c2414                 lea      ecx, [esp + 0x14]
0055D6AE  e8dd810700               call     0x5d5890
0055D6B3  8d4c2414                 lea      ecx, [esp + 0x14]
0055D6B7  89442410                 mov      dword ptr [esp + 0x10], eax
0055D6BB  e8b0810700               call     0x5d5870
0055D6C0  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0055D6C4  8b542414                 mov      edx, dword ptr [esp + 0x14]
0055D6C8  8d460a                   lea      eax, [esi + 0xa]
0055D6CB  890d28738800             mov      dword ptr [0x887328], ecx
0055D6D1  8d4c2414                 lea      ecx, [esp + 0x14]
0055D6D5  89442418                 mov      dword ptr [esp + 0x18], eax
0055D6D9  89152c738800             mov      dword ptr [0x88732c], edx
0055D6DF  a330738800               mov      dword ptr [0x887330], eax
0055D6E4  e897810700               call     0x5d5880
0055D6E9  8d045b                   lea      eax, [ebx + ebx*2]
0055D6EC  99                       cdq      
0055D6ED  83e203                   and      edx, 3
0055D6F0  03c2                     add      eax, edx
0055D6F2  c1f802                   sar      eax, 2
0055D6F5  3be8                     cmp      ebp, eax
0055D6F7  0f8cc5000000             jl       0x55d7c2
0055D6FD  a128738800               mov      eax, dword ptr [0x887328]
0055D702  8b3530738800             mov      esi, dword ptr [0x887330]
0055D708  3bc7                     cmp      eax, edi
0055D70A  741a                     je       0x55d726
0055D70C  b92c738800               mov      ecx, 0x88732c
0055D711  e87a810700               call     0x5d5890
0055D716  2b0528738800             sub      eax, dword ptr [0x887328]
0055D71C  3bc6                     cmp      eax, esi
0055D71E  7d04                     jge      0x55d724
0055D720  2bf0                     sub      esi, eax
0055D722  eb02                     jmp      0x55d726
0055D724  33f6                     xor      esi, esi
0055D726  8d4c2414                 lea      ecx, [esp + 0x14]
0055D72A  e861810700               call     0x5d5890
0055D72F  8d4c2414                 lea      ecx, [esp + 0x14]
0055D733  89442410                 mov      dword ptr [esp + 0x10], eax
0055D737  e834810700               call     0x5d5870
0055D73C  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0055D740  8b542414                 mov      edx, dword ptr [esp + 0x14]
0055D744  8d460a                   lea      eax, [esi + 0xa]
0055D747  890d28738800             mov      dword ptr [0x887328], ecx
0055D74D  8d4c2414                 lea      ecx, [esp + 0x14]
0055D751  89442418                 mov      dword ptr [esp + 0x18], eax
0055D755  89152c738800             mov      dword ptr [0x88732c], edx
0055D75B  a330738800               mov      dword ptr [0x887330], eax
0055D760  e81b810700               call     0x5d5880
0055D765  eb5b                     jmp      0x55d7c2
0055D767  a0dceda800               mov      al, byte ptr [0xa8eddc]
0055D76C  84c0                     test     al, al
0055D76E  752e                     jne      0x55d79e
0055D770  8d4c2414                 lea      ecx, [esp + 0x14]
0055D774  c70560eba80002000000     mov      dword ptr [0xa8eb60], 2
0055D77E  e8bdb41600               call     0x6c8c40
0055D783  a348738800               mov      dword ptr [0x887348], eax
0055D788  8b442414                 mov      eax, dword ptr [esp + 0x14]
0055D78C  b902000000               mov      ecx, 2
0055D791  a34c738800               mov      dword ptr [0x88734c], eax
0055D796  890d50738800             mov      dword ptr [0x887350], ecx
0055D79C  eb24                     jmp      0x55d7c2
0055D79E  8b3560eba800             mov      esi, dword ptr [0xa8eb60]
0055D7A4  8d4c2414                 lea      ecx, [esp + 0x14]
0055D7A8  e893b41600               call     0x6c8c40
0055D7AD  8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0055D7B1  a348738800               mov      dword ptr [0x887348], eax
0055D7B6  890d4c738800             mov      dword ptr [0x88734c], ecx
0055D7BC  893550738800             mov      dword ptr [0x887350], esi
0055D7C2  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055D7C7  85c0                     test     eax, eax
0055D7C9  7409                     je       0x55d7d4
0055D7CB  83f805                   cmp      eax, 5
0055D7CE  0f85a4000000             jne      0x55d878
0055D7D4  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055D7DA  8a8730060000             mov      al, byte ptr [edi + 0x630]
0055D7E0  84c0                     test     al, al
0055D7E2  743d                     je       0x55d821
0055D7E4  8b8720060000             mov      eax, dword ptr [edi + 0x620]
0055D7EA  8bb728060000             mov      esi, dword ptr [edi + 0x628]
0055D7F0  81c720060000             add      edi, 0x620
0055D7F6  83f8ff                   cmp      eax, -1
0055D7F9  7410                     je       0x55d80b
0055D7FB  8d4f04                   lea      ecx, [edi + 4]
0055D7FE  e83db41600               call     0x6c8c40
0055D803  2b07                     sub      eax, dword ptr [edi]
0055D805  3bc6                     cmp      eax, esi
0055D807  7d06                     jge      0x55d80f
0055D809  2bf0                     sub      esi, eax
0055D80B  85f6                     test     esi, esi
0055D80D  7f12                     jg       0x55d821
0055D80F  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0055D815  c6823006000000           mov      byte ptr [edx + 0x630], 0
0055D81C  e85f691200               call     0x684180
0055D821  a130b2a800               mov      eax, dword ptr [0xa8b230]
0055D826  8b882c060000             mov      ecx, dword ptr [eax + 0x62c]
0055D82C  85c9                     test     ecx, ecx
0055D82E  7448                     je       0x55d878
0055D830  e81b750700               call     0x5d4d50
0055D835  e846f8f2ff               call     0x48d080
0055D83A  e821ddfdff               call     0x53b560
0055D83F  8b0d24738800             mov      ecx, dword ptr [0x887324]
0055D845  8b11                     mov      edx, dword ptr [ecx]
0055D847  ff525c                   call     dword ptr [edx + 0x5c]
0055D84A  b9e8f78700               mov      ecx, 0x87f7e8
0055D84F  e82c6cf9ff               call     0x4f4480
0055D854  e807090000               call     0x55e160
0055D859  8a0da0e9a800             mov      cl, byte ptr [0xa8e9a0]
0055D85F  33c0                     xor      eax, eax
0055D861  5f                       pop      edi
0055D862  5e                       pop      esi
0055D863  84c9                     test     cl, cl
0055D865  5d                       pop      ebp
0055D866  c60558cdab0000           mov      byte ptr [0xabcd58], 0
0055D86D  0f94c0                   sete     al
0055D870  5b                       pop      ebx
0055D871  81c4b4010000             add      esp, 0x1b4
0055D877  c3                       ret      
0055D878  8b0df8d5a800             mov      ecx, dword ptr [0xa8d5f8]
0055D87E  f6c102                   test     cl, 2
0055D881  757c                     jne      0x55d8ff
0055D883  a1a0eda800               mov      eax, dword ptr [0xa8eda0]
0055D888  33ff                     xor      edi, edi
0055D88A  3bc7                     cmp      eax, edi
0055D88C  7573                     jne      0x55d901
0055D88E  a080eda800               mov      al, byte ptr [0xa8ed80]
0055D893  84c0                     test     al, al
0055D895  746a                     je       0x55d901
0055D897  8d44243c                 lea      eax, [esp + 0x3c]
0055D89B  8d4c2440                 lea      ecx, [esp + 0x40]
0055D89F  50                       push     eax
0055D8A0  8d54243c                 lea      edx, [esp + 0x3c]
0055D8A4  51                       push     ecx
0055D8A5  52                       push     edx
0055D8A6  b9e8f78700               mov      ecx, 0x87f7e8
0055D8AB  e8706af9ff               call     0x4f4320
0055D8B0  8d4c2438                 lea      ecx, [esp + 0x38]
0055D8B4  e827060000               call     0x55dee0
0055D8B9  a0b4b8a800               mov      al, byte ptr [0xa8b8b4]
0055D8BE  84c0                     test     al, al
0055D8C0  7407                     je       0x55d8c9
0055D8C2  32c9                     xor      cl, cl
0055D8C4  e817190000               call     0x55f1e0
0055D8C9  a184eda800               mov      eax, dword ptr [0xa8ed84]
0055D8CE  83e007                   and      eax, 7
0055D8D1  3c07                     cmp      al, 7
0055D8D3  7513                     jne      0x55d8e8
0055D8D5  833d38b2a80004           cmp      dword ptr [0xa8b238], 4
0055D8DC  750a                     jne      0x55d8e8
0055D8DE  b9c0e9a800               mov      ecx, 0xa8e9c0
0055D8E3  e8384cfeff               call     0x542520
0055D8E8  e8834af7ff               call     0x4d2370
0055D8ED  b9e8f78700               mov      ecx, 0x87f7e8
0055D8F2  e8896bf9ff               call     0x4f4480
0055D8F7  8b0df8d5a800             mov      ecx, dword ptr [0xa8d5f8]
0055D8FD  eb02                     jmp      0x55d901
0055D8FF  33ff                     xor      edi, edi
0055D901  8bc1                     mov      eax, ecx
0055D903  c6059deda80000           mov      byte ptr [0xa8ed9d], 0
0055D90A  83e001                   and      eax, 1
0055D90D  7509                     jne      0x55d918
0055D90F  f6c102                   test     cl, 2
0055D912  0f84ab020000             je       0x55dbc3
0055D918  3bc7                     cmp      eax, edi
0055D91A  0f8434010000             je       0x55da54
0055D920  8d4c2444                 lea      ecx, [esp + 0x44]
0055D924  51                       push     ecx
0055D925  8b0d24738800             mov      ecx, dword ptr [0x887324]
0055D92B  e840881700               call     0x6d6170
0055D930  8b10                     mov      edx, dword ptr [eax]
0055D932  8d4c2410                 lea      ecx, [esp + 0x10]
0055D936  89542410                 mov      dword ptr [esp + 0x10], edx
0055D93A  6a08                     push     8
0055D93C  8b4004                   mov      eax, dword ptr [eax + 4]
0055D93F  51                       push     ecx
0055D940  b98cd5a800               mov      ecx, 0xa8d58c
0055D945  8944241c                 mov      dword ptr [esp + 0x1c], eax
0055D949  e89261f1ff               call     0x473ae0
0055D94E  8b15c8eca800             mov      edx, dword ptr [0xa8ecc8]
0055D954  8d44241c                 lea      eax, [esp + 0x1c]
0055D958  6a04                     push     4
0055D95A  50                       push     eax
0055D95B  b98cd5a800               mov      ecx, 0xa8d58c
0055D960  89542424                 mov      dword ptr [esp + 0x24], edx
0055D964  e87761f1ff               call     0x473ae0
0055D969  33f6                     xor      esi, esi
0055D96B  897c2420                 mov      dword ptr [esp + 0x20], edi
0055D96F  397c241c                 cmp      dword ptr [esp + 0x1c], edi
0055D973  7e44                     jle      0x55d9b9
0055D975  8b0dbceca800             mov      ecx, dword ptr [0xa8ecbc]
0055D97B  8b14b1                   mov      edx, dword ptr [ecx + esi*4]
0055D97E  8d4c2428                 lea      ecx, [esp + 0x28]
0055D982  52                       push     edx
0055D983  e828911800               call     0x6e6ab0
0055D988  8a4804                   mov      cl, byte ptr [eax + 4]
0055D98B  84c9                     test     cl, cl
0055D98D  7505                     jne      0x55d994
0055D98F  83c9ff                   or       ecx, 0xffffffff
0055D992  eb12                     jmp      0x55d9a6
0055D994  8b00                     mov      eax, dword ptr [eax]
0055D996  81e1ff000000             and      ecx, 0xff
0055D99C  c1e118                   shl      ecx, 0x18
0055D99F  25ffffff00               and      eax, 0xffffff
0055D9A4  0bc8                     or       ecx, eax
0055D9A6  8b542420                 mov      edx, dword ptr [esp + 0x20]
0055D9AA  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0055D9AE  03d1                     add      edx, ecx
0055D9B0  46                       inc      esi
0055D9B1  3bf0                     cmp      esi, eax
0055D9B3  89542420                 mov      dword ptr [esp + 0x20], edx
0055D9B7  7cbc                     jl       0x55d975
0055D9B9  8d4c2420                 lea      ecx, [esp + 0x20]
0055D9BD  6a04                     push     4
0055D9BF  51                       push     ecx
0055D9C0  b98cd5a800               mov      ecx, 0xa8d58c
0055D9C5  e81661f1ff               call     0x473ae0
0055D9CA  33f6                     xor      esi, esi
0055D9CC  397c241c                 cmp      dword ptr [esp + 0x1c], edi
0055D9D0  7e4e                     jle      0x55da20
0055D9D2  8b15bceca800             mov      edx, dword ptr [0xa8ecbc]
0055D9D8  8d4c2428                 lea      ecx, [esp + 0x28]
0055D9DC  8b04b2                   mov      eax, dword ptr [edx + esi*4]
0055D9DF  50                       push     eax
0055D9E0  e8cb901800               call     0x6e6ab0
0055D9E5  8a4804                   mov      cl, byte ptr [eax + 4]
0055D9E8  84c9                     test     cl, cl
0055D9EA  7505                     jne      0x55d9f1
0055D9EC  83c9ff                   or       ecx, 0xffffffff
0055D9EF  eb13                     jmp      0x55da04
0055D9F1  8b10                     mov      edx, dword ptr [eax]
0055D9F3  81e1ff000000             and      ecx, 0xff
0055D9F9  c1e118                   shl      ecx, 0x18
0055D9FC  81e2ffffff00             and      edx, 0xffffff
0055DA02  0bca                     or       ecx, edx
0055DA04  8d442430                 lea      eax, [esp + 0x30]
0055DA08  894c2430                 mov      dword ptr [esp + 0x30], ecx
0055DA0C  6a04                     push     4
0055DA0E  50                       push     eax
0055DA0F  b98cd5a800               mov      ecx, 0xa8d58c
0055DA14  e8c760f1ff               call     0x473ae0
0055DA19  46                       inc      esi
0055DA1A  3b74241c                 cmp      esi, dword ptr [esp + 0x1c]
0055DA1E  7cb2                     jl       0x55d9d2
0055DA20  6a04                     push     4
0055DA22  68fccdab00               push     0xabcdfc
0055DA27  b98cd5a800               mov      ecx, 0xa8d58c
0055DA2C  e8af60f1ff               call     0x473ae0
0055DA31  b98cd5a800               mov      ecx, 0xa8d58c
0055DA36  6a04                     push     4
0055DA38  6800ceab00               push     0xabce00
0055DA3D  e89e60f1ff               call     0x473ae0
0055DA42  8b0df8d5a800             mov      ecx, dword ptr [0xa8d5f8]
0055DA48  893dfccdab00             mov      dword ptr [0xabcdfc], edi
0055DA4E  893d00ceab00             mov      dword ptr [0xabce00], edi
0055DA54  f6c102                   test     cl, 2
0055DA57  0f8466010000             je       0x55dbc3
0055DA5D  8d4c2410                 lea      ecx, [esp + 0x10]
0055DA61  6a08                     push     8
0055DA63  51                       push     ecx
0055DA64  b98cd5a800               mov      ecx, 0xa8d58c
0055DA69  e8a260f1ff               call     0x473b10
0055DA6E  83f808                   cmp      eax, 8
0055DA71  7510                     jne      0x55da83
0055DA73  8b0d24738800             mov      ecx, dword ptr [0x887324]
0055DA79  8d542410                 lea      edx, [esp + 0x10]
0055DA7D  52                       push     edx
0055DA7E  e87d851700               call     0x6d6000
0055DA83  8d44241c                 lea      eax, [esp + 0x1c]
0055DA87  6a04                     push     4
0055DA89  50                       push     eax
0055DA8A  b98cd5a800               mov      ecx, 0xa8d58c
0055DA8F  e87c60f1ff               call     0x473b10
0055DA94  83f804                   cmp      eax, 4
0055DA97  0f85ef000000             jne      0x55db8c
0055DA9D  a1c8eca800               mov      eax, dword ptr [0xa8ecc8]
0055DAA2  33f6                     xor      esi, esi
0055DAA4  3bc7                     cmp      eax, edi
0055DAA6  897c2420                 mov      dword ptr [esp + 0x20], edi
0055DAAA  7e45                     jle      0x55daf1
0055DAAC  8b0dbceca800             mov      ecx, dword ptr [0xa8ecbc]
0055DAB2  8b14b1                   mov      edx, dword ptr [ecx + esi*4]
0055DAB5  8d4c2428                 lea      ecx, [esp + 0x28]
0055DAB9  52                       push     edx
0055DABA  e8f18f1800               call     0x6e6ab0
0055DABF  8a4804                   mov      cl, byte ptr [eax + 4]
0055DAC2  84c9                     test     cl, cl
0055DAC4  7505                     jne      0x55dacb
0055DAC6  83c9ff                   or       ecx, 0xffffffff
0055DAC9  eb12                     jmp      0x55dadd
0055DACB  8b00                     mov      eax, dword ptr [eax]
0055DACD  81e1ff000000             and      ecx, 0xff
0055DAD3  c1e118                   shl      ecx, 0x18
0055DAD6  25ffffff00               and      eax, 0xffffff
0055DADB  0bc8                     or       ecx, eax
0055DADD  8b542420                 mov      edx, dword ptr [esp + 0x20]
0055DAE1  a1c8eca800               mov      eax, dword ptr [0xa8ecc8]
0055DAE6  03d1                     add      edx, ecx
0055DAE8  46                       inc      esi
0055DAE9  3bf0                     cmp      esi, eax
0055DAEB  89542420                 mov      dword ptr [esp + 0x20], edx
0055DAEF  7cbb                     jl       0x55daac
0055DAF1  8d4c2434                 lea      ecx, [esp + 0x34]
0055DAF5  6a04                     push     4
0055DAF7  51                       push     ecx
0055DAF8  b98cd5a800               mov      ecx, 0xa8d58c
0055DAFD  e80e60f1ff               call     0x473b10
0055DB02  8b542434                 mov      edx, dword ptr [esp + 0x34]
0055DB06  8b442420                 mov      eax, dword ptr [esp + 0x20]
0055DB0A  3bd0                     cmp      edx, eax
0055DB0C  7405                     je       0x55db13
0055DB0E  e87d01f3ff               call     0x48dc90
0055DB13  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0055DB17  33f6                     xor      esi, esi
0055DB19  3bc7                     cmp      eax, edi
0055DB1B  c605f22c820001           mov      byte ptr [0x822cf2], 1
0055DB22  7e61                     jle      0x55db85
0055DB24  8d442430                 lea      eax, [esp + 0x30]
0055DB28  6a04                     push     4
0055DB2A  50                       push     eax
0055DB2B  b98cd5a800               mov      ecx, 0xa8d58c
0055DB30  e8db5ff1ff               call     0x473b10
0055DB35  83f804                   cmp      eax, 4
0055DB38  7542                     jne      0x55db7c
0055DB3A  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
0055DB3E  8d542444                 lea      edx, [esp + 0x44]
0055DB42  51                       push     ecx
0055DB43  52                       push     edx
0055DB44  8d4c2430                 lea      ecx, [esp + 0x30]
0055DB48  c644243400               mov      byte ptr [esp + 0x34], 0
0055DB4D  e83e1b0000               call     0x55f690
0055DB52  8d4c2428                 lea      ecx, [esp + 0x28]
0055DB56  e895941800               call     0x6e6ff0
0055DB5B  3bc7                     cmp      eax, edi
0055DB5D  741d                     je       0x55db7c
0055DB5F  8b4c2434                 mov      ecx, dword ptr [esp + 0x34]
0055DB63  8b542420                 mov      edx, dword ptr [esp + 0x20]
0055DB67  3bca                     cmp      ecx, edx
0055DB69  7411                     je       0x55db7c
0055DB6B  8b10                     mov      edx, dword ptr [eax]
0055DB6D  8bc8                     mov      ecx, eax
0055DB6F  ff924c010000             call     dword ptr [edx + 0x14c]
0055DB75  c605f22c820000           mov      byte ptr [0x822cf2], 0
0055DB7C  8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0055DB80  46                       inc      esi
0055DB81  3bf0                     cmp      esi, eax
0055DB83  7c9f                     jl       0x55db24
0055DB85  c605f22c820001           mov      byte ptr [0x822cf2], 1
0055DB8C  6a04                     push     4
0055DB8E  68fccdab00               push     0xabcdfc
0055DB93  b98cd5a800               mov      ecx, 0xa8d58c
0055DB98  e8735ff1ff               call     0x473b10
0055DB9D  b98cd5a800               mov      ecx, 0xa8d58c
0055DBA2  6a04                     push     4
0055DBA4  6800ceab00               push     0xabce00
0055DBA9  e8625ff1ff               call     0x473b10
0055DBAE  b9e8f78700               mov      ecx, 0x87f7e8
0055DBB3  57                       push     edi
0055DBB4  e83767f9ff               call     0x4f42f0
0055DBB9  b9e8f78700               mov      ecx, 0x87f7e8
0055DBBE  e8bd68f9ff               call     0x4f4480
0055DBC3  b990038a00               mov      ecx, 0x8a0390
0055DBC8  e8633effff               call     0x551a30
0055DBCD  393d38b2a800             cmp      dword ptr [0xa8b238], edi
0055DBD3  0f85c0000000             jne      0x55dc99
0055DBD9  a008ceab00               mov      al, byte ptr [0xabce08]
0055DBDE  84c0                     test     al, al
0055DBE0  0f85b3000000             jne      0x55dc99
0055DBE6  a130b2a800               mov      eax, dword ptr [0xa8b230]
0055DBEB  83c9ff                   or       ecx, 0xffffffff
0055DBEE  c60508ceab0001           mov      byte ptr [0xabce08], 1
0055DBF5  8d54244c                 lea      edx, [esp + 0x4c]
0055DBF9  8db85c120000             lea      edi, [eax + 0x125c]
0055DBFF  33c0                     xor      eax, eax
0055DC01  f2ae                     repne scasb al, byte ptr es:[edi]
0055DC03  f7d1                     not      ecx
0055DC05  2bf9                     sub      edi, ecx
0055DC07  6a2e                     push     0x2e
0055DC09  8bc1                     mov      eax, ecx
0055DC0B  8bf7                     mov      esi, edi
0055DC0D  8bfa                     mov      edi, edx
0055DC0F  c1e902                   shr      ecx, 2
0055DC12  f3a5                     rep movsd dword ptr es:[edi], dword ptr [esi]
0055DC14  8bc8                     mov      ecx, eax
0055DC16  83e103                   and      ecx, 3
0055DC19  f3a4                     rep movsb byte ptr es:[edi], byte ptr [esi]
0055DC1B  8d4c2450                 lea      ecx, [esp + 0x50]
0055DC1F  c684245401000000         mov      byte ptr [esp + 0x154], 0
0055DC27  51                       push     ecx
0055DC28  e8c3b12600               call     0x7c8df0
0055DC2D  83c408                   add      esp, 8
0055DC30  85c0                     test     eax, eax
0055DC32  7403                     je       0x55dc37
0055DC34  c60000                   mov      byte ptr [eax], 0
0055DC37  bf68a08200               mov      edi, 0x82a068
0055DC3C  83c9ff                   or       ecx, 0xffffffff
0055DC3F  33c0                     xor      eax, eax
0055DC41  8d54244c                 lea      edx, [esp + 0x4c]
0055DC45  f2ae                     repne scasb al, byte ptr es:[edi]
0055DC47  f7d1                     not      ecx
0055DC49  2bf9                     sub      edi, ecx
0055DC4B  8bf7                     mov      esi, edi
0055DC4D  8bd9                     mov      ebx, ecx
0055DC4F  8bfa                     mov      edi, edx
0055DC51  83c9ff                   or       ecx, 0xffffffff
0055DC54  f2ae                     repne scasb al, byte ptr es:[edi]
0055DC56  8bcb                     mov      ecx, ebx
0055DC58  4f                       dec      edi
0055DC59  c1e902                   shr      ecx, 2
0055DC5C  f3a5                     rep movsd dword ptr es:[edi], dword ptr [esi]
0055DC5E  a130b2a800               mov      eax, dword ptr [0xa8b230]
0055DC63  8bcb                     mov      ecx, ebx
0055DC65  83e103                   and      ecx, 3
0055DC68  05da130000               add      eax, 0x13da
0055DC6D  f3a4                     rep movsb byte ptr es:[edi], byte ptr [esi]
0055DC6F  50                       push     eax
0055DC70  8d8c2458010000           lea      ecx, [esp + 0x158]
0055DC77  685ca08200               push     0x82a05c
0055DC7C  51                       push     ecx
0055DC7D  e8e2c82600               call     0x7ca564
0055DC82  83c40c                   add      esp, 0xc
0055DC85  8d942454010000           lea      edx, [esp + 0x154]
0055DC8C  8d4c244c                 lea      ecx, [esp + 0x4c]
0055DC90  6a00                     push     0
0055DC92  e859f21100               call     0x67cef0
0055DC97  33ff                     xor      edi, edi
0055DC99  b978f78700               mov      ecx, 0x87f778
0055DC9E  e80dd3ffff               call     0x55afb0
0055DCA3  a108eca800               mov      eax, dword ptr [0xa8ec08]
0055DCA8  8b1530a08200             mov      edx, dword ptr [0x82a030]
0055DCAE  8b0d70f78700             mov      ecx, dword ptr [0x87f770]
0055DCB4  50                       push     eax
0055DCB5  89542428                 mov      dword ptr [esp + 0x28], edx
0055DCB9  e80219ffff               call     0x54f5c0
0055DCBE  84c0                     test     al, al
0055DCC0  7555                     jne      0x55dd17
0055DCC2  a10ceca800               mov      eax, dword ptr [0xa8ec0c]
0055DCC7  8b0d70f78700             mov      ecx, dword ptr [0x87f770]
0055DCCD  50                       push     eax
0055DCCE  e8ed18ffff               call     0x54f5c0
0055DCD3  84c0                     test     al, al
0055DCD5  7540                     jne      0x55dd17
0055DCD7  a100eca800               mov      eax, dword ptr [0xa8ec00]
0055DCDC  8b0d70f78700             mov      ecx, dword ptr [0x87f770]
0055DCE2  50                       push     eax
0055DCE3  e8d818ffff               call     0x54f5c0
0055DCE8  84c0                     test     al, al
0055DCEA  7515                     jne      0x55dd01
0055DCEC  a104eca800               mov      eax, dword ptr [0xa8ec04]
0055DCF1  8b0d70f78700             mov      ecx, dword ptr [0x87f770]
0055DCF7  50                       push     eax
0055DCF8  e8c318ffff               call     0x54f5c0
0055DCFD  84c0                     test     al, al
0055DCFF  7429                     je       0x55dd2a
0055DD01  a1dcf88700               mov      eax, dword ptr [0x87f8dc]
0055DD06  8b0de0f88700             mov      ecx, dword ptr [0x87f8e0]
0055DD0C  3bc1                     cmp      eax, ecx
0055DD0E  7f02                     jg       0x55dd12
0055DD10  8bc1                     mov      eax, ecx
0055DD12  c1e008                   shl      eax, 8
0055DD15  eb0f                     jmp      0x55dd26
0055DD17  db442424                 fild     dword ptr [esp + 0x24]
0055DD1B  d80d34a08200             fmul     dword ptr [0x82a034]
0055DD21  e8da812600               call     0x7c5f00
0055DD26  89442424                 mov      dword ptr [esp + 0x24], eax
0055DD2A  a114ceab00               mov      eax, dword ptr [0xabce14]
0055DD2F  f6c401                   test     ah, 1
0055DD32  7413                     je       0x55dd47
0055DD34  8d442424                 lea      eax, [esp + 0x24]
0055DD38  6a01                     push     1
0055DD3A  50                       push     eax
0055DD3B  6a06                     push     6
0055DD3D  b9e8f78700               mov      ecx, 0x87f7e8
0055DD42  e8f9baf4ff               call     0x4a9840
0055DD47  a114ceab00               mov      eax, dword ptr [0xabce14]
0055DD4C  f6c410                   test     ah, 0x10
0055DD4F  7413                     je       0x55dd64
0055DD51  8d4c2424                 lea      ecx, [esp + 0x24]
0055DD55  6a01                     push     1
0055DD57  51                       push     ecx
0055DD58  6a02                     push     2
0055DD5A  b9e8f78700               mov      ecx, 0x87f7e8
0055DD5F  e8dcbaf4ff               call     0x4a9840
0055DD64  f60514ceab0001           test     byte ptr [0xabce14], 1
0055DD6B  7412                     je       0x55dd7f
0055DD6D  8d542424                 lea      edx, [esp + 0x24]
0055DD71  6a01                     push     1
0055DD73  52                       push     edx
0055DD74  57                       push     edi
0055DD75  b9e8f78700               mov      ecx, 0x87f7e8
0055DD7A  e8c1baf4ff               call     0x4a9840
0055DD7F  f60514ceab0010           test     byte ptr [0xabce14], 0x10
0055DD86  7413                     je       0x55dd9b
0055DD88  8d442424                 lea      eax, [esp + 0x24]
0055DD8C  6a01                     push     1
0055DD8E  50                       push     eax
0055DD8F  6a04                     push     4
0055DD91  b9e8f78700               mov      ecx, 0x87f7e8
0055DD96  e8a5baf4ff               call     0x4a9840
0055DD9B  e8b0970d00               call     0x637550
0055DDA0  b960bca800               mov      ecx, 0xa8bc60
0055DDA5  e886660700               call     0x5d4430
0055DDAA  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055DDAF  83f803                   cmp      eax, 3
0055DDB2  7405                     je       0x55ddb9
0055DDB4  83f804                   cmp      eax, 4
0055DDB7  7554                     jne      0x55de0d
0055DDB9  8b0d3cb2a800             mov      ecx, dword ptr [0xa8b23c]
0055DDBF  3bcf                     cmp      ecx, edi
0055DDC1  744a                     je       0x55de0d
0055DDC3  8b11                     mov      edx, dword ptr [ecx]
0055DDC5  ff5204                   call     dword ptr [edx + 4]
0055DDC8  84c0                     test     al, al
0055DDCA  7541                     jne      0x55de0d
0055DDCC  a1dcf88700               mov      eax, dword ptr [0x87f8dc]
0055DDD1  8b0d24f98700             mov      ecx, dword ptr [0x87f924]
0055DDD7  c1e00b                   shl      eax, 0xb
0055DDDA  8d84081c280000           lea      eax, [eax + ecx + 0x281c]
0055DDE1  8b00                     mov      eax, dword ptr [eax]
0055DDE3  3bc7                     cmp      eax, edi
0055DDE5  7426                     je       0x55de0d
0055DDE7  83b83001000001           cmp      dword ptr [eax + 0x130], 1
0055DDEE  7509                     jne      0x55ddf9
0055DDF0  f6802c01000018           test     byte ptr [eax + 0x12c], 0x18
0055DDF7  7414                     je       0x55de0d
0055DDF9  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0055DDFF  6a02                     push     2
0055DE01  57                       push     edi
0055DE02  8d8a18020000             lea      ecx, [edx + 0x218]
0055DE08  e8d3e90f00               call     0x65c7e0
0055DE0D  ff1530157e00             call     dword ptr [0x7e1530]
0055DE13  2b055cb5a800             sub      eax, dword ptr [0xa8b55c]
0055DE19  3de8030000               cmp      eax, 0x3e8
0055DE1E  7e05                     jle      0x55de25
0055DE20  b8e8030000               mov      eax, 0x3e8
0055DE25  8b1560b5a800             mov      edx, dword ptr [0xa8b560]
0055DE2B  8b0d64b5a800             mov      ecx, dword ptr [0xa8b564]
0055DE31  03d0                     add      edx, eax
0055DE33  41                       inc      ecx
0055DE34  891560b5a800             mov      dword ptr [0xa8b560], edx
0055DE3A  890d64b5a800             mov      dword ptr [0xa8b564], ecx
0055DE40  e81b940e00               call     0x647260
0055DE45  e806970d00               call     0x637550
0055DE4A  e831f2f2ff               call     0x48d080
0055DE4F  a0493da800               mov      al, byte ptr [0xa83d49]
0055DE54  84c0                     test     al, al
0055DE56  7570                     jne      0x55dec8
0055DE58  a0d0eca800               mov      al, byte ptr [0xa8ecd0]
0055DE5D  84c0                     test     al, al
0055DE5F  7567                     jne      0x55dec8
0055DE61  a0c0418b00               mov      al, byte ptr [0x8b41c0]
0055DE66  84c0                     test     al, al
0055DE68  755e                     jne      0x55dec8
0055DE6A  a0483da800               mov      al, byte ptr [0xa83d48]
0055DE6F  84c0                     test     al, al
0055DE71  7555                     jne      0x55dec8
0055DE73  8b1584eda800             mov      edx, dword ptr [0xa8ed84]
0055DE79  a18477b000               mov      eax, dword ptr [0xb07784]
0055DE7E  42                       inc      edx
0055DE7F  3bc7                     cmp      eax, edi
0055DE81  891584eda800             mov      dword ptr [0xa8ed84], edx
0055DE87  7411                     je       0x55de9a
0055DE89  8bca                     mov      ecx, edx
0055DE8B  3bc1                     cmp      eax, ecx
0055DE8D  7d0b                     jge      0x55de9a
0055DE8F  e8fc631200               call     0x684290
0055DE94  893d8477b000             mov      dword ptr [0xb07784], edi
0055DE9A  e8c1020000               call     0x55e160
0055DE9F  e8cc7d1c00               call     0x725c70
0055DEA4  e8c7930d00               call     0x637270
0055DEA9  8a0da0e9a800             mov      cl, byte ptr [0xa8e9a0]
0055DEAF  33c0                     xor      eax, eax
0055DEB1  5f                       pop      edi
0055DEB2  5e                       pop      esi
0055DEB3  84c9                     test     cl, cl
0055DEB5  5d                       pop      ebp
0055DEB6  c60558cdab0000           mov      byte ptr [0xabcd58], 0
0055DEBD  0f94c0                   sete     al
0055DEC0  5b                       pop      ebx
0055DEC1  81c4b4010000             add      esp, 0x1b4
0055DEC7  c3                       ret      
0055DEC8  c60558cdab0000           mov      byte ptr [0xabcd58], 0
0055DECF  5f                       pop      edi
0055DED0  5e                       pop      esi
0055DED1  5d                       pop      ebp
0055DED2  b001                     mov      al, 1
0055DED4  5b                       pop      ebx
0055DED5  81c4b4010000             add      esp, 0x1b4
0055DEDB  c3                       ret      
0055DEDC  90                       nop      
0055DEDD  90                       nop      
0055DEDE  90                       nop      
0055DEDF  90                       nop      
0055DEE0  83ec08                   sub      esp, 8
0055DEE3  53                       push     ebx
0055DEE4  55                       push     ebp
0055DEE5  56                       push     esi
0055DEE6  8be9                     mov      ebp, ecx
0055DEE8  e833050000               call     0x55e420
0055DEED  8b4500                   mov      eax, dword ptr [ebp]
0055DEF0  85c0                     test     eax, eax
0055DEF2  0f845d020000             je       0x55e155
0055DEF8  80e4f7                   and      ah, 0xf7
0055DEFB  57                       push     edi
0055DEFC  8bf8                     mov      edi, eax
