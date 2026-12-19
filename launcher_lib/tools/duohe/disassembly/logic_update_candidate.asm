# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
0055AFB0  e93b2d7400               jmp      0xc9dcf0
0055AFB5  90                       nop      
0055AFB6  90                       nop      
0055AFB7  90                       nop      
0055AFB8  90                       nop      
0055AFB9  894c2400                 mov      dword ptr [esp], ecx
0055AFBD  8b0dd8408b00             mov      ecx, dword ptr [0x8b40d8]
0055AFC3  53                       push     ebx
0055AFC4  55                       push     ebp
0055AFC5  56                       push     esi
0055AFC6  42                       inc      edx
0055AFC7  33c0                     xor      eax, eax
0055AFC9  83cbff                   or       ebx, 0xffffffff
0055AFCC  57                       push     edi
0055AFCD  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055AFD3  891540cdab00             mov      dword ptr [0xabcd40], edx
0055AFD9  85c9                     test     ecx, ecx
0055AFDB  a3dc3ca800               mov      dword ptr [0xa83cdc], eax
0055AFE0  0f8e97010000             jle      0x55b17d
0055AFE6  8b0dcc408b00             mov      ecx, dword ptr [0x8b40cc]
0055AFEC  8b3481                   mov      esi, dword ptr [ecx + eax*4]
0055AFEF  8a87be340000             mov      al, byte ptr [edi + 0x34be]
0055AFF5  84c0                     test     al, al
0055AFF7  7424                     je       0x55b01d
0055AFF9  8b15d8ccab00             mov      edx, dword ptr [0xabccd8]
0055AFFF  6a00                     push     0
0055B001  6a00                     push     0
0055B003  52                       push     edx
0055B004  6a00                     push     0
0055B006  6a32                     push     0x32
0055B008  8bce                     mov      ecx, esi
0055B00A  e891a31800               call     0x6e53a0
0055B00F  84c0                     test     al, al
0055B011  0f8547010000             jne      0x55b15e
0055B017  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055B01D  8a87aa340000             mov      al, byte ptr [edi + 0x34aa]
0055B023  84c0                     test     al, al
0055B025  747c                     je       0x55b0a3
0055B027  a1d8ccab00               mov      eax, dword ptr [0xabccd8]
0055B02C  6a00                     push     0
0055B02E  6a00                     push     0
0055B030  50                       push     eax
0055B031  6a00                     push     0
0055B033  6a1b                     push     0x1b
0055B035  8bce                     mov      ecx, esi
0055B037  e864a31800               call     0x6e53a0
0055B03C  84c0                     test     al, al
0055B03E  0f851a010000             jne      0x55b15e
0055B044  8b0dd8ccab00             mov      ecx, dword ptr [0xabccd8]
0055B04A  6a00                     push     0
0055B04C  6a00                     push     0
0055B04E  51                       push     ecx
0055B04F  6a00                     push     0
0055B051  6a1c                     push     0x1c
0055B053  8bce                     mov      ecx, esi
0055B055  e846a31800               call     0x6e53a0
0055B05A  84c0                     test     al, al
0055B05C  0f85fc000000             jne      0x55b15e
0055B062  8b15d8ccab00             mov      edx, dword ptr [0xabccd8]
0055B068  6a00                     push     0
0055B06A  6a00                     push     0
0055B06C  52                       push     edx
0055B06D  6a00                     push     0
0055B06F  6a24                     push     0x24
0055B071  8bce                     mov      ecx, esi
0055B073  e828a31800               call     0x6e53a0
0055B078  84c0                     test     al, al
0055B07A  0f85de000000             jne      0x55b15e
0055B080  a1d8ccab00               mov      eax, dword ptr [0xabccd8]
0055B085  6a00                     push     0
0055B087  6a00                     push     0
0055B089  50                       push     eax
0055B08A  6a00                     push     0
0055B08C  6a25                     push     0x25
0055B08E  8bce                     mov      ecx, esi
0055B090  e80ba31800               call     0x6e53a0
0055B095  84c0                     test     al, al
0055B097  0f85c1000000             jne      0x55b15e
0055B09D  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055B0A3  8a87ab340000             mov      al, byte ptr [edi + 0x34ab]
0055B0A9  84c0                     test     al, al
0055B0AB  7438                     je       0x55b0e5
0055B0AD  8b0dd8ccab00             mov      ecx, dword ptr [0xabccd8]
0055B0B3  6a00                     push     0
0055B0B5  6a00                     push     0
0055B0B7  51                       push     ecx
0055B0B8  6a00                     push     0
0055B0BA  6a2d                     push     0x2d
0055B0BC  8bce                     mov      ecx, esi
0055B0BE  e8dda21800               call     0x6e53a0
0055B0C3  84c0                     test     al, al
0055B0C5  0f8593000000             jne      0x55b15e
0055B0CB  8b15d8ccab00             mov      edx, dword ptr [0xabccd8]
0055B0D1  6a00                     push     0
0055B0D3  6a00                     push     0
0055B0D5  52                       push     edx
0055B0D6  6a00                     push     0
0055B0D8  6a2e                     push     0x2e
0055B0DA  8bce                     mov      ecx, esi
0055B0DC  e8bfa21800               call     0x6e53a0
0055B0E1  84c0                     test     al, al
0055B0E3  7579                     jne      0x55b15e
0055B0E5  a1d8ccab00               mov      eax, dword ptr [0xabccd8]
0055B0EA  6a00                     push     0
0055B0EC  6a00                     push     0
0055B0EE  50                       push     eax
0055B0EF  6a00                     push     0
0055B0F1  6a0d                     push     0xd
0055B0F3  8bce                     mov      ecx, esi
0055B0F5  e8a6a21800               call     0x6e53a0
0055B0FA  84c0                     test     al, al
0055B0FC  7560                     jne      0x55b15e
0055B0FE  8b0dd8ccab00             mov      ecx, dword ptr [0xabccd8]
0055B104  6a00                     push     0
0055B106  6a00                     push     0
0055B108  51                       push     ecx
0055B109  6a00                     push     0
0055B10B  6a33                     push     0x33
0055B10D  8bce                     mov      ecx, esi
0055B10F  e88ca21800               call     0x6e53a0
0055B114  84c0                     test     al, al
0055B116  7546                     jne      0x55b15e
0055B118  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055B11E  399fe8110000             cmp      dword ptr [edi + 0x11e8], ebx
0055B124  743e                     je       0x55b164
0055B126  8b97e8110000             mov      edx, dword ptr [edi + 0x11e8]
0055B12C  8b87f0110000             mov      eax, dword ptr [edi + 0x11f0]
0055B132  3bd3                     cmp      edx, ebx
0055B134  740e                     je       0x55b144
0055B136  8b0d84eda800             mov      ecx, dword ptr [0xa8ed84]
0055B13C  2bca                     sub      ecx, edx
0055B13E  3bc8                     cmp      ecx, eax
0055B140  7d06                     jge      0x55b148
0055B142  2bc1                     sub      eax, ecx
0055B144  85c0                     test     eax, eax
0055B146  751c                     jne      0x55b164
0055B148  8b15d8ccab00             mov      edx, dword ptr [0xabccd8]
0055B14E  6a00                     push     0
0055B150  6a00                     push     0
0055B152  52                       push     edx
0055B153  6a00                     push     0
0055B155  6a0e                     push     0xe
0055B157  8bce                     mov      ecx, esi
0055B159  e842a21800               call     0x6e53a0
0055B15E  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055B164  a1dc3ca800               mov      eax, dword ptr [0xa83cdc]
0055B169  8b0dd8408b00             mov      ecx, dword ptr [0x8b40d8]
0055B16F  40                       inc      eax
0055B170  3bc1                     cmp      eax, ecx
0055B172  a3dc3ca800               mov      dword ptr [0xa83cdc], eax
0055B177  0f8c69feffff             jl       0x55afe6
0055B17D  8b87e8110000             mov      eax, dword ptr [edi + 0x11e8]
0055B183  8d97e8110000             lea      edx, [edi + 0x11e8]
0055B189  3bc3                     cmp      eax, ebx
0055B18B  744b                     je       0x55b1d8
0055B18D  8b4a08                   mov      ecx, dword ptr [edx + 8]
0055B190  8b2d84eda800             mov      ebp, dword ptr [0xa8ed84]
0055B196  8bf0                     mov      esi, eax
0055B198  3bf3                     cmp      esi, ebx
0055B19A  740a                     je       0x55b1a6
0055B19C  8bc5                     mov      eax, ebp
0055B19E  2bc6                     sub      eax, esi
0055B1A0  3bc1                     cmp      eax, ecx
0055B1A2  7d06                     jge      0x55b1aa
0055B1A4  2bc8                     sub      ecx, eax
0055B1A6  85c9                     test     ecx, ecx
0055B1A8  752e                     jne      0x55b1d8
0055B1AA  8b0a                     mov      ecx, dword ptr [edx]
0055B1AC  3bcb                     cmp      ecx, ebx
0055B1AE  7416                     je       0x55b1c6
0055B1B0  8b4208                   mov      eax, dword ptr [edx + 8]
0055B1B3  2be9                     sub      ebp, ecx
0055B1B5  8bcd                     mov      ecx, ebp
0055B1B7  3bc8                     cmp      ecx, eax
0055B1B9  7d04                     jge      0x55b1bf
0055B1BB  2bc1                     sub      eax, ecx
0055B1BD  eb02                     jmp      0x55b1c1
0055B1BF  33c0                     xor      eax, eax
0055B1C1  894208                   mov      dword ptr [edx + 8], eax
0055B1C4  891a                     mov      dword ptr [edx], ebx
0055B1C6  6a02                     push     2
0055B1C8  b9e8f78700               mov      ecx, 0x87f7e8
0055B1CD  e81e91f9ff               call     0x4f42f0
0055B1D2  8b3d30b2a800             mov      edi, dword ptr [0xa8b230]
0055B1D8  c687aa34000000           mov      byte ptr [edi + 0x34aa], 0
0055B1DF  a130b2a800               mov      eax, dword ptr [0xa8b230]
0055B1E4  c680a934000000           mov      byte ptr [eax + 0x34a9], 0
0055B1EB  8b0d30b2a800             mov      ecx, dword ptr [0xa8b230]
0055B1F1  c681ab34000000           mov      byte ptr [ecx + 0x34ab], 0
0055B1F8  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0055B1FE  c682be34000000           mov      byte ptr [edx + 0x34be], 0
0055B205  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
0055B20B  8a83f0170000             mov      al, byte ptr [ebx + 0x17f0]
0055B211  84c0                     test     al, al
0055B213  7479                     je       0x55b28e
0055B215  dd8340160000             fld      qword ptr [ebx + 0x1640]
0055B21B  dc1d00287e00             fcomp    qword ptr [0x7e2800]
0055B221  dfe0                     fnstsw   ax
0055B223  f6c440                   test     ah, 0x40
0055B226  7566                     jne      0x55b28e
0055B228  8b2d30b2a800             mov      ebp, dword ptr [0xa8b230]
0055B22E  8b3d84eda800             mov      edi, dword ptr [0xa8ed84]
0055B234  8b9518120000             mov      edx, dword ptr [ebp + 0x1218]
0055B23A  8b8520120000             mov      eax, dword ptr [ebp + 0x1220]
0055B240  8db518120000             lea      esi, [ebp + 0x1218]
0055B246  83faff                   cmp      edx, -1
0055B249  740a                     je       0x55b255
0055B24B  8bcf                     mov      ecx, edi
0055B24D  2bca                     sub      ecx, edx
0055B24F  3bc8                     cmp      ecx, eax
0055B251  7d06                     jge      0x55b259
0055B253  2bc1                     sub      eax, ecx
0055B255  85c0                     test     eax, eax
0055B257  7541                     jne      0x55b29a
0055B259  dd8340160000             fld      qword ptr [ebx + 0x1640]
0055B25F  dc0df8277e00             fmul     qword ptr [0x7e27f8]
0055B265  e896ac2600               call     0x7c5f00
0055B26A  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0055B26E  893e                     mov      dword ptr [esi], edi
0055B270  894e04                   mov      dword ptr [esi + 4], ecx
0055B273  b9e8f78700               mov      ecx, 0x87f7e8
0055B278  894608                   mov      dword ptr [esi + 8], eax
0055B27B  e84018f5ff               call     0x4acac0
0055B280  8b2d30b2a800             mov      ebp, dword ptr [0xa8b230]
0055B286  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
0055B28C  eb06                     jmp      0x55b294
0055B28E  8b2d30b2a800             mov      ebp, dword ptr [0xa8b230]
0055B294  8b3d84eda800             mov      edi, dword ptr [0xa8ed84]
0055B29A  8bc7                     mov      eax, edi
0055B29C  b978000000               mov      ecx, 0x78
0055B2A1  99                       cdq      
0055B2A2  f7f9                     idiv     ecx
0055B2A4  85d2                     test     edx, edx
0055B2A6  751c                     jne      0x55b2c4
0055B2A8  b9e8f78700               mov      ecx, 0x87f7e8
0055B2AD  e84ece0100               call     0x578100
0055B2B2  8b2d30b2a800             mov      ebp, dword ptr [0xa8b230]
0055B2B8  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
0055B2BE  8b3d84eda800             mov      edi, dword ptr [0xa8ed84]
0055B2C4  8b4500                   mov      eax, dword ptr [ebp]
0055B2C7  f6c410                   test     ah, 0x10
0055B2CA  7471                     je       0x55b33d
0055B2CC  dd8348160000             fld      qword ptr [ebx + 0x1648]
0055B2D2  dc1d00287e00             fcomp    qword ptr [0x7e2800]
0055B2D8  dfe0                     fnstsw   ax
0055B2DA  f6c440                   test     ah, 0x40
0055B2DD  755e                     jne      0x55b33d
0055B2DF  8b9524120000             mov      edx, dword ptr [ebp + 0x1224]
0055B2E5  8b852c120000             mov      eax, dword ptr [ebp + 0x122c]
0055B2EB  8db524120000             lea      esi, [ebp + 0x1224]
0055B2F1  83faff                   cmp      edx, -1
0055B2F4  740a                     je       0x55b300
0055B2F6  8bcf                     mov      ecx, edi
0055B2F8  2bca                     sub      ecx, edx
0055B2FA  3bc8                     cmp      ecx, eax
0055B2FC  7d06                     jge      0x55b304
0055B2FE  2bc1                     sub      eax, ecx
0055B300  85c0                     test     eax, eax
0055B302  7539                     jne      0x55b33d
0055B304  dd8348160000             fld      qword ptr [ebx + 0x1648]
0055B30A  dc0df8277e00             fmul     qword ptr [0x7e27f8]
0055B310  e8ebab2600               call     0x7c5f00
0055B315  8b542418                 mov      edx, dword ptr [esp + 0x18]
0055B319  893e                     mov      dword ptr [esi], edi
0055B31B  895604                   mov      dword ptr [esi + 4], edx
0055B31E  b9e8f78700               mov      ecx, 0x87f7e8
0055B323  894608                   mov      dword ptr [esi + 8], eax
0055B326  e89518f5ff               call     0x4acbc0
0055B32B  8b2d30b2a800             mov      ebp, dword ptr [0xa8b230]
0055B331  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
0055B337  8b3d84eda800             mov      edi, dword ptr [0xa8ed84]
0055B33D  8b8530350000             mov      eax, dword ptr [ebp + 0x3530]
0055B343  8b8d2c350000             mov      ecx, dword ptr [ebp + 0x352c]
0055B349  3bc1                     cmp      eax, ecx
0055B34B  0f8486010000             je       0x55b4d7
0055B351  dd8368160000             fld      qword ptr [ebx + 0x1668]
0055B357  dc1d00287e00             fcomp    qword ptr [0x7e2800]
0055B35D  dfe0                     fnstsw   ax
0055B35F  f6c440                   test     ah, 0x40
0055B362  0f856f010000             jne      0x55b4d7
0055B368  8b8d48120000             mov      ecx, dword ptr [ebp + 0x1248]
0055B36E  8b8550120000             mov      eax, dword ptr [ebp + 0x1250]
0055B374  83f9ff                   cmp      ecx, -1
0055B377  7408                     je       0x55b381
0055B379  2bf9                     sub      edi, ecx
0055B37B  3bf8                     cmp      edi, eax
0055B37D  7d0a                     jge      0x55b389
0055B37F  2bc7                     sub      eax, edi
0055B381  85c0                     test     eax, eax
0055B383  0f854e010000             jne      0x55b4d7
0055B389  e882edfdff               call     0x53a110
0055B38E  84c0                     test     al, al
0055B390  7544                     jne      0x55b3d6
0055B392  e889edfdff               call     0x53a120
0055B397  84c0                     test     al, al
0055B399  753b                     jne      0x55b3d6
0055B39B  e83007feff               call     0x53bad0
0055B3A0  84c0                     test     al, al
0055B3A2  7532                     jne      0x55b3d6
0055B3A4  e85700feff               call     0x53b400
0055B3A9  84c0                     test     al, al
0055B3AB  740e                     je       0x55b3bb
0055B3AD  8b0dec91ba00             mov      ecx, dword ptr [0xba91ec]
0055B3B3  8b911c010000             mov      edx, dword ptr [ecx + 0x11c]
0055B3B9  eb4e                     jmp      0x55b409
0055B3BB  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
0055B3C1  dd8168160000             fld      qword ptr [ecx + 0x1668]
0055B3C7  dc0df8277e00             fmul     qword ptr [0x7e27f8]
0055B3CD  e82eab2600               call     0x7c5f00
0055B3D2  8bd0                     mov      edx, eax
0055B3D4  eb33                     jmp      0x55b409
0055B3D6  8b0de091ba00             mov      ecx, dword ptr [0xba91e0]
0055B3DC  8b911c010000             mov      edx, dword ptr [ecx + 0x11c]
0055B3E2  90                       nop      
0055B3E3  90                       nop      
0055B3E4  90                       nop      
0055B3E5  90                       nop      
0055B3E6  90                       nop      
0055B3E7  90                       nop      
0055B3E8  90                       nop      
0055B3E9  90                       nop      
0055B3EA  90                       nop      
0055B3EB  90                       nop      
0055B3EC  90                       nop      
0055B3ED  90                       nop      
0055B3EE  90                       nop      
0055B3EF  90                       nop      
0055B3F0  90                       nop      
0055B3F1  90                       nop      
0055B3F2  90                       nop      
0055B3F3  90                       nop      
0055B3F4  90                       nop      
0055B3F5  90                       nop      
0055B3F6  90                       nop      
0055B3F7  90                       nop      
0055B3F8  90                       nop      
0055B3F9  90                       nop      
0055B3FA  90                       nop      
0055B3FB  90                       nop      
0055B3FC  90                       nop      
0055B3FD  90                       nop      
0055B3FE  90                       nop      
0055B3FF  90                       nop      
0055B400  90                       nop      
0055B401  90                       nop      
0055B402  90                       nop      
0055B403  90                       nop      
0055B404  90                       nop      
0055B405  90                       nop      
0055B406  90                       nop      
0055B407  90                       nop      
0055B408  90                       nop      
0055B409  8b0d30b2a800             mov      ecx, dword ptr [0xa8b230]
0055B40F  a184eda800               mov      eax, dword ptr [0xa8ed84]
0055B414  81c148120000             add      ecx, 0x1248
0055B41A  8901                     mov      dword ptr [ecx], eax
0055B41C  8b442418                 mov      eax, dword ptr [esp + 0x18]
0055B420  894104                   mov      dword ptr [ecx + 4], eax
0055B423  895108                   mov      dword ptr [ecx + 8], edx
0055B426  8b0d30b2a800             mov      ecx, dword ptr [0xa8b230]
0055B42C  33d2                     xor      edx, edx
0055B42E  8b8130350000             mov      eax, dword ptr [ecx + 0x3530]
0055B434  85c0                     test     eax, eax
0055B436  0f9ec2                   setle    dl
0055B439  4a                       dec      edx
0055B43A  23c2                     and      eax, edx
0055B43C  898130350000             mov      dword ptr [ecx + 0x3530], eax
0055B442  a1e0718800               mov      eax, dword ptr [0x8871e0]
0055B447  dd8070160000             fld      qword ptr [eax + 0x1670]
0055B44D  dc0dc02a7e00             fmul     qword ptr [0x7e2ac0]
0055B453  e8a8aa2600               call     0x7c5f00
0055B458  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0055B45E  8b8a2c350000             mov      ecx, dword ptr [edx + 0x352c]
0055B464  8bb230350000             mov      esi, dword ptr [edx + 0x3530]
0055B46A  3bf1                     cmp      esi, ecx
0055B46C  7d20                     jge      0x55b48e
0055B46E  2bc8                     sub      ecx, eax
0055B470  898a2c350000             mov      dword ptr [edx + 0x352c], ecx
0055B476  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0055B47C  8b822c350000             mov      eax, dword ptr [edx + 0x352c]
0055B482  8b8a30350000             mov      ecx, dword ptr [edx + 0x3530]
0055B488  3bc1                     cmp      eax, ecx
0055B48A  7f22                     jg       0x55b4ae
0055B48C  eb1e                     jmp      0x55b4ac
0055B48E  03c8                     add      ecx, eax
0055B490  898a2c350000             mov      dword ptr [edx + 0x352c], ecx
0055B496  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0055B49C  8b822c350000             mov      eax, dword ptr [edx + 0x352c]
0055B4A2  8b8a30350000             mov      ecx, dword ptr [edx + 0x3530]
0055B4A8  3bc1                     cmp      eax, ecx
0055B4AA  7c02                     jl       0x55b4ae
0055B4AC  8bc1                     mov      eax, ecx
0055B4AE  89822c350000             mov      dword ptr [edx + 0x352c], eax
0055B4B4  8b0d30b2a800             mov      ecx, dword ptr [0xa8b230]
0055B4BA  c681ab34000001           mov      byte ptr [ecx + 0x34ab], 1
0055B4C1  b9e8f78700               mov      ecx, 0x87f7e8
0055B4C6  e8f52ff5ff               call     0x4ae4c0
0055B4CB  6a01                     push     1
0055B4CD  b9e8f78700               mov      ecx, 0x87f7e8
0055B4D2  e8198ef9ff               call     0x4f42f0
0055B4D7  e834e26c00               call     0xc29710
0055B4DC  e8cf6c1c00               call     0x7221b0
0055B4E1  b9d8f58700               mov      ecx, 0x87f5d8
0055B4E6  e805d7edff               call     0x438bf0
0055B4EB  b9f8c5ab00               mov      ecx, 0xabc5f8
0055B4F0  e8db2fffff               call     0x54e4d0
0055B4F5  33ff                     xor      edi, edi
0055B4F7  8d4c2420                 lea      ecx, [esp + 0x20]
0055B4FB  57                       push     edi
0055B4FC  57                       push     edi
0055B4FD  e83e060000               call     0x55bb40
0055B502  a1f8408b00               mov      eax, dword ptr [0x8b40f8]
0055B507  b90a000000               mov      ecx, 0xa
0055B50C  3bc7                     cmp      eax, edi
0055B50E  c7442420649f7e00         mov      dword ptr [esp + 0x20], 0x7e9f64
0055B516  894c2434                 mov      dword ptr [esp + 0x34], ecx
0055B51A  897c2430                 mov      dword ptr [esp + 0x30], edi
0055B51E  7e62                     jle      0x55b582
0055B520  8b442428                 mov      eax, dword ptr [esp + 0x28]
0055B524  eb04                     jmp      0x55b52a
0055B526  8b4c2434                 mov      ecx, dword ptr [esp + 0x34]
0055B52A  8b15ec408b00             mov      edx, dword ptr [0x8b40ec]
0055B530  8d34ba                   lea      esi, [edx + edi*4]
0055B533  8b542430                 mov      edx, dword ptr [esp + 0x30]
0055B537  3bd0                     cmp      edx, eax
0055B539  7c24                     jl       0x55b55f
0055B53B  8a54242d                 mov      dl, byte ptr [esp + 0x2d]
0055B53F  84d2                     test     dl, dl
0055B541  7504                     jne      0x55b547
0055B543  85c0                     test     eax, eax
0055B545  7530                     jne      0x55b577
0055B547  85c9                     test     ecx, ecx
0055B549  7e2c                     jle      0x55b577
0055B54B  03c1                     add      eax, ecx
0055B54D  6a00                     push     0
0055B54F  50                       push     eax
0055B550  8b442428                 mov      eax, dword ptr [esp + 0x28]
0055B554  8d4c2428                 lea      ecx, [esp + 0x28]
0055B558  ff5008                   call     dword ptr [eax + 8]
0055B55B  84c0                     test     al, al
0055B55D  7414                     je       0x55b573
0055B55F  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
0055B563  8b542424                 mov      edx, dword ptr [esp + 0x24]
0055B567  8bc1                     mov      eax, ecx
0055B569  41                       inc      ecx
0055B56A  894c2430                 mov      dword ptr [esp + 0x30], ecx
0055B56E  8b0e                     mov      ecx, dword ptr [esi]
0055B570  890c82                   mov      dword ptr [edx + eax*4], ecx
0055B573  8b442428                 mov      eax, dword ptr [esp + 0x28]
0055B577  8b0df8408b00             mov      ecx, dword ptr [0x8b40f8]
0055B57D  47                       inc      edi
0055B57E  3bf9                     cmp      edi, ecx
0055B580  7ca4                     jl       0x55b526
0055B582  8b442430                 mov      eax, dword ptr [esp + 0x30]
0055B586  33f6                     xor      esi, esi
0055B588  85c0                     test     eax, eax
0055B58A  7e15                     jle      0x55b5a1
0055B58C  8b442424                 mov      eax, dword ptr [esp + 0x24]
0055B590  8b0cb0                   mov      ecx, dword ptr [eax + esi*4]
0055B593  8b11                     mov      edx, dword ptr [ecx]
0055B595  ff525c                   call     dword ptr [edx + 0x5c]
0055B598  8b442430                 mov      eax, dword ptr [esp + 0x30]
0055B59C  46                       inc      esi
0055B59D  3bf0                     cmp      esi, eax
0055B59F  7ceb                     jl       0x55b58c
0055B5A1  a118028a00               mov      eax, dword ptr [0x8a0218]
0055B5A6  8d70ff                   lea      esi, [eax - 1]
0055B5A9  85f6                     test     esi, esi
0055B5AB  7c11                     jl       0x55b5be
0055B5AD  8b0d0c028a00             mov      ecx, dword ptr [0x8a020c]
0055B5B3  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B5B6  8b11                     mov      edx, dword ptr [ecx]
0055B5B8  ff525c                   call     dword ptr [edx + 0x5c]
0055B5BB  4e                       dec      esi
0055B5BC  79ef                     jns      0x55b5ad
0055B5BE  e8cd3d0a00               call     0x5ff390
0055B5C3  e8884bffff               call     0x550150
0055B5C8  e8f3f0fdff               call     0x53a6c0
0055B5CD  a1e04bb000               mov      eax, dword ptr [0xb04be0]
0055B5D2  8d70ff                   lea      esi, [eax - 1]
0055B5D5  85f6                     test     esi, esi
0055B5D7  7c11                     jl       0x55b5ea
0055B5D9  8b0dd44bb000             mov      ecx, dword ptr [0xb04bd4]
0055B5DF  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B5E2  8b11                     mov      edx, dword ptr [ecx]
0055B5E4  ff525c                   call     dword ptr [edx + 0x5c]
0055B5E7  4e                       dec      esi
0055B5E8  79ef                     jns      0x55b5d9
0055B5EA  32d2                     xor      dl, dl
0055B5EC  b906000000               mov      ecx, 6
0055B5F1  e85a97ffff               call     0x554d50
0055B5F6  e8a59ef6ff               call     0x4c54a0
0055B5FB  8b7c2410                 mov      edi, dword ptr [esp + 0x10]
0055B5FF  33f6                     xor      esi, esi
0055B601  8b4710                   mov      eax, dword ptr [edi + 0x10]
0055B604  85c0                     test     eax, eax
0055B606  7e13                     jle      0x55b61b
0055B608  8b4704                   mov      eax, dword ptr [edi + 4]
0055B60B  8b0cb0                   mov      ecx, dword ptr [eax + esi*4]
0055B60E  8b11                     mov      edx, dword ptr [ecx]
0055B610  ff525c                   call     dword ptr [edx + 0x5c]
0055B613  8b4710                   mov      eax, dword ptr [edi + 0x10]
0055B616  46                       inc      esi
0055B617  3bf0                     cmp      esi, eax
0055B619  7ced                     jl       0x55b608
0055B61B  a138b2a800               mov      eax, dword ptr [0xa8b238]
0055B620  85c0                     test     eax, eax
0055B622  7427                     je       0x55b64b
0055B624  83f805                   cmp      eax, 5
0055B627  7422                     je       0x55b64b
0055B629  a1103ea800               mov      eax, dword ptr [0xa83e10]
0055B62E  33f6                     xor      esi, esi
0055B630  85c0                     test     eax, eax
0055B632  7e17                     jle      0x55b64b
0055B634  a1043ea800               mov      eax, dword ptr [0xa83e04]
0055B639  8b0cb0                   mov      ecx, dword ptr [eax + esi*4]
0055B63C  8b11                     mov      edx, dword ptr [ecx]
0055B63E  ff525c                   call     dword ptr [edx + 0x5c]
0055B641  a1103ea800               mov      eax, dword ptr [0xa83e10]
0055B646  46                       inc      esi
0055B647  3bf0                     cmp      esi, eax
0055B649  7ce9                     jl       0x55b634
0055B64B  e8c01cfeff               call     0x53d310
0055B650  e83b58ecff               call     0x420e90
0055B655  b9e8f78700               mov      ecx, 0x87f7e8
0055B65A  e881050100               call     0x56bbe0
0055B65F  8b0d24738800             mov      ecx, dword ptr [0x887324]
0055B665  8b01                     mov      eax, dword ptr [ecx]
0055B667  ff505c                   call     dword ptr [eax + 0x5c]
0055B66A  a1403ea800               mov      eax, dword ptr [0xa83e40]
0055B66F  33f6                     xor      esi, esi
0055B671  85c0                     test     eax, eax
0055B673  7e18                     jle      0x55b68d
0055B675  8b0d343ea800             mov      ecx, dword ptr [0xa83e34]
0055B67B  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B67E  8b11                     mov      edx, dword ptr [ecx]
0055B680  ff525c                   call     dword ptr [edx + 0x5c]
0055B683  a1403ea800               mov      eax, dword ptr [0xa83e40]
0055B688  46                       inc      esi
0055B689  3bf0                     cmp      esi, eax
0055B68B  7ce8                     jl       0x55b675
0055B68D  a13802a800               mov      eax, dword ptr [0xa80238]
0055B692  33f6                     xor      esi, esi
0055B694  85c0                     test     eax, eax
0055B696  7e1b                     jle      0x55b6b3
0055B698  a12c02a800               mov      eax, dword ptr [0xa8022c]
0055B69D  8b0cb0                   mov      ecx, dword ptr [eax + esi*4]
0055B6A0  85c9                     test     ecx, ecx
0055B6A2  7405                     je       0x55b6a9
0055B6A4  8b11                     mov      edx, dword ptr [ecx]
0055B6A6  ff525c                   call     dword ptr [edx + 0x5c]
0055B6A9  a13802a800               mov      eax, dword ptr [0xa80238]
0055B6AE  46                       inc      esi
0055B6AF  3bf0                     cmp      esi, eax
0055B6B1  7ce5                     jl       0x55b698
0055B6B3  b9e8f78700               mov      ecx, 0x87f7e8
0055B6B8  e85334f5ff               call     0x4aeb10
0055B6BD  5f                       pop      edi
0055B6BE  5e                       pop      esi
0055B6BF  5d                       pop      ebp
0055B6C0  5b                       pop      ebx
0055B6C1  85c0                     test     eax, eax
0055B6C3  7433                     je       0x55b6f8
0055B6C5  b9e8f78700               mov      ecx, 0x87f7e8
0055B6CA  e84134f5ff               call     0x4aeb10
0055B6CF  059c000000               add      eax, 0x9c
0055B6D4  8b08                     mov      ecx, dword ptr [eax]
0055B6D6  894c2404                 mov      dword ptr [esp + 4], ecx
0055B6DA  8d4c2404                 lea      ecx, [esp + 4]
0055B6DE  8b5004                   mov      edx, dword ptr [eax + 4]
0055B6E1  51                       push     ecx
0055B6E2  8b0d24738800             mov      ecx, dword ptr [0x887324]
0055B6E8  8954240c                 mov      dword ptr [esp + 0xc], edx
0055B6EC  8b4008                   mov      eax, dword ptr [eax + 8]
0055B6EF  89442410                 mov      dword ptr [esp + 0x10], eax
0055B6F3  e878a91700               call     0x6d6070
0055B6F8  8b442414                 mov      eax, dword ptr [esp + 0x14]
0055B6FC  c7442410849f7e00         mov      dword ptr [esp + 0x10], 0x7e9f84
0055B704  85c0                     test     eax, eax
0055B706  7411                     je       0x55b719
0055B708  8a4c241d                 mov      cl, byte ptr [esp + 0x1d]
0055B70C  84c9                     test     cl, cl
0055B70E  7409                     je       0x55b719
0055B710  50                       push     eax
0055B711  e827d42600               call     0x7c8b3d
0055B716  83c404                   add      esp, 4
0055B719  83c428                   add      esp, 0x28
0055B71C  c3                       ret      
0055B71D  90                       nop      
0055B71E  90                       nop      
0055B71F  90                       nop      
0055B720  83ec10                   sub      esp, 0x10
0055B723  53                       push     ebx
0055B724  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
0055B72A  55                       push     ebp
0055B72B  56                       push     esi
0055B72C  8a83f0170000             mov      al, byte ptr [ebx + 0x17f0]
0055B732  57                       push     edi
0055B733  84c0                     test     al, al
0055B735  8be9                     mov      ebp, ecx
0055B737  746d                     je       0x55b7a6
0055B739  dd8340160000             fld      qword ptr [ebx + 0x1640]
0055B73F  dc1d00287e00             fcomp    qword ptr [0x7e2800]
0055B745  dfe0                     fnstsw   ax
0055B747  f6c440                   test     ah, 0x40
0055B74A  755a                     jne      0x55b7a6
0055B74C  a130b2a800               mov      eax, dword ptr [0xa8b230]
0055B751  8b3d84eda800             mov      edi, dword ptr [0xa8ed84]
0055B757  8b9018120000             mov      edx, dword ptr [eax + 0x1218]
0055B75D  8db018120000             lea      esi, [eax + 0x1218]
0055B763  83faff                   cmp      edx, -1
0055B766  8b4608                   mov      eax, dword ptr [esi + 8]
0055B769  740a                     je       0x55b775
0055B76B  8bcf                     mov      ecx, edi
0055B76D  2bca                     sub      ecx, edx
0055B76F  3bc8                     cmp      ecx, eax
0055B771  7d06                     jge      0x55b779
0055B773  2bc1                     sub      eax, ecx
0055B775  85c0                     test     eax, eax
0055B777  7533                     jne      0x55b7ac
0055B779  dd8340160000             fld      qword ptr [ebx + 0x1640]
0055B77F  dc0df8277e00             fmul     qword ptr [0x7e27f8]
0055B785  e876a72600               call     0x7c5f00
0055B78A  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0055B78E  893e                     mov      dword ptr [esi], edi
0055B790  894e04                   mov      dword ptr [esi + 4], ecx
0055B793  b9e8f78700               mov      ecx, 0x87f7e8
0055B798  894608                   mov      dword ptr [esi + 8], eax
0055B79B  e82013f5ff               call     0x4acac0
0055B7A0  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
0055B7A6  8b3d84eda800             mov      edi, dword ptr [0xa8ed84]
0055B7AC  8b3530b2a800             mov      esi, dword ptr [0xa8b230]
0055B7B2  8b06                     mov      eax, dword ptr [esi]
0055B7B4  f6c410                   test     ah, 0x10
0055B7B7  745f                     je       0x55b818
0055B7B9  dd8348160000             fld      qword ptr [ebx + 0x1648]
0055B7BF  dc1d00287e00             fcomp    qword ptr [0x7e2800]
0055B7C5  dfe0                     fnstsw   ax
0055B7C7  f6c440                   test     ah, 0x40
0055B7CA  754c                     jne      0x55b818
0055B7CC  8b9624120000             mov      edx, dword ptr [esi + 0x1224]
0055B7D2  8b862c120000             mov      eax, dword ptr [esi + 0x122c]
0055B7D8  81c624120000             add      esi, 0x1224
0055B7DE  83faff                   cmp      edx, -1
0055B7E1  740a                     je       0x55b7ed
0055B7E3  8bcf                     mov      ecx, edi
0055B7E5  2bca                     sub      ecx, edx
0055B7E7  3bc8                     cmp      ecx, eax
0055B7E9  7d06                     jge      0x55b7f1
0055B7EB  2bc1                     sub      eax, ecx
0055B7ED  85c0                     test     eax, eax
0055B7EF  7527                     jne      0x55b818
0055B7F1  dd8348160000             fld      qword ptr [ebx + 0x1648]
0055B7F7  dc0df8277e00             fmul     qword ptr [0x7e27f8]
0055B7FD  e8fea62600               call     0x7c5f00
0055B802  8b542418                 mov      edx, dword ptr [esp + 0x18]
0055B806  893e                     mov      dword ptr [esi], edi
0055B808  895604                   mov      dword ptr [esi + 4], edx
0055B80B  b9e8f78700               mov      ecx, 0x87f7e8
0055B810  894608                   mov      dword ptr [esi + 8], eax
0055B813  e8a813f5ff               call     0x4acbc0
0055B818  8b4510                   mov      eax, dword ptr [ebp + 0x10]
0055B81B  33ff                     xor      edi, edi
0055B81D  85c0                     test     eax, eax
0055B81F  7e55                     jle      0x55b876
0055B821  8b4504                   mov      eax, dword ptr [ebp + 4]
0055B824  8b34b8                   mov      esi, dword ptr [eax + edi*4]
0055B827  85f6                     test     esi, esi
0055B829  7443                     je       0x55b86e
0055B82B  8a4e14                   mov      cl, byte ptr [esi + 0x14]
0055B82E  c0e902                   shr      cl, 2
0055B831  80e101                   and      cl, 1
0055B834  884c2413                 mov      byte ptr [esp + 0x13], cl
0055B838  7434                     je       0x55b86e
0055B83A  8b8674060000             mov      eax, dword ptr [esi + 0x674]
0055B840  85c0                     test     eax, eax
0055B842  742a                     je       0x55b86e
0055B844  8a86cd030000             mov      al, byte ptr [esi + 0x3cd]
0055B84A  84c0                     test     al, al
0055B84C  7520                     jne      0x55b86e
0055B84E  8b8674060000             mov      eax, dword ptr [esi + 0x674]
0055B854  85c0                     test     eax, eax
0055B856  750a                     jne      0x55b862
0055B858  6803400080               push     0x80004003
0055B85D  e8be0e2800               call     0x7dc720
0055B862  8bb674060000             mov      esi, dword ptr [esi + 0x674]
0055B868  56                       push     esi
0055B869  8b16                     mov      edx, dword ptr [esi]
0055B86B  ff5240                   call     dword ptr [edx + 0x40]
0055B86E  8b4510                   mov      eax, dword ptr [ebp + 0x10]
0055B871  47                       inc      edi
0055B872  3bf8                     cmp      edi, eax
0055B874  7cab                     jl       0x55b821
0055B876  5f                       pop      edi
0055B877  5e                       pop      esi
0055B878  5d                       pop      ebp
0055B879  5b                       pop      ebx
0055B87A  83c410                   add      esp, 0x10
0055B87D  c3                       ret      
0055B87E  90                       nop      
0055B87F  90                       nop      
0055B880  57                       push     edi
0055B881  8b7c2408                 mov      edi, dword ptr [esp + 8]
0055B885  85ff                     test     edi, edi
0055B887  7454                     je       0x55b8dd
0055B889  8b07                     mov      eax, dword ptr [edi]
0055B88B  8bcf                     mov      ecx, edi
0055B88D  ff502c                   call     dword ptr [eax + 0x2c]
0055B890  83f82c                   cmp      eax, 0x2c
0055B893  7548                     jne      0x55b8dd
0055B895  8b0dd8408b00             mov      ecx, dword ptr [0x8b40d8]
0055B89B  33d2                     xor      edx, edx
0055B89D  85c9                     test     ecx, ecx
0055B89F  7e3c                     jle      0x55b8dd
0055B8A1  56                       push     esi
0055B8A2  8b35cc408b00             mov      esi, dword ptr [0x8b40cc]
0055B8A8  3b3c96                   cmp      edi, dword ptr [esi + edx*4]
0055B8AB  752a                     jne      0x55b8d7
0055B8AD  3bd1                     cmp      edx, ecx
0055B8AF  7d25                     jge      0x55b8d6
0055B8B1  49                       dec      ecx
0055B8B2  8bc2                     mov      eax, edx
0055B8B4  3bd1                     cmp      edx, ecx
0055B8B6  890dd8408b00             mov      dword ptr [0x8b40d8], ecx
0055B8BC  7d18                     jge      0x55b8d6
0055B8BE  8b4c8604                 mov      ecx, dword ptr [esi + eax*4 + 4]
0055B8C2  890c86                   mov      dword ptr [esi + eax*4], ecx
0055B8C5  8b0dd8408b00             mov      ecx, dword ptr [0x8b40d8]
0055B8CB  8b35cc408b00             mov      esi, dword ptr [0x8b40cc]
0055B8D1  40                       inc      eax
0055B8D2  3bc1                     cmp      eax, ecx
0055B8D4  7ce8                     jl       0x55b8be
0055B8D6  4a                       dec      edx
0055B8D7  42                       inc      edx
0055B8D8  3bd1                     cmp      edx, ecx
0055B8DA  7ccc                     jl       0x55b8a8
0055B8DC  5e                       pop      esi
0055B8DD  5f                       pop      edi
0055B8DE  c20800                   ret      8
0055B8E1  90                       nop      
0055B8E2  90                       nop      
0055B8E3  90                       nop      
0055B8E4  90                       nop      
0055B8E5  90                       nop      
0055B8E6  90                       nop      
0055B8E7  90                       nop      
0055B8E8  90                       nop      
0055B8E9  90                       nop      
0055B8EA  90                       nop      
0055B8EB  90                       nop      
0055B8EC  90                       nop      
0055B8ED  90                       nop      
0055B8EE  90                       nop      
0055B8EF  90                       nop      
0055B8F0  a1b8e9a800               mov      eax, dword ptr [0xa8e9b8]
0055B8F5  56                       push     esi
0055B8F6  8d70ff                   lea      esi, [eax - 1]
0055B8F9  85f6                     test     esi, esi
0055B8FB  7c1b                     jl       0x55b918
0055B8FD  8b0dace9a800             mov      ecx, dword ptr [0xa8e9ac]
0055B903  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B906  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B90C  84c0                     test     al, al
0055B90E  7405                     je       0x55b915
0055B910  8b11                     mov      edx, dword ptr [ecx]
0055B912  ff525c                   call     dword ptr [edx + 0x5c]
0055B915  4e                       dec      esi
0055B916  79e5                     jns      0x55b8fd
0055B918  a1a0418b00               mov      eax, dword ptr [0x8b41a0]
0055B91D  8d70ff                   lea      esi, [eax - 1]
0055B920  85f6                     test     esi, esi
0055B922  7c1b                     jl       0x55b93f
0055B924  8b0d94418b00             mov      ecx, dword ptr [0x8b4194]
0055B92A  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B92D  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B933  84c0                     test     al, al
0055B935  7405                     je       0x55b93c
0055B937  8b11                     mov      edx, dword ptr [ecx]
0055B939  ff525c                   call     dword ptr [edx + 0x5c]
0055B93C  4e                       dec      esi
0055B93D  79e5                     jns      0x55b924
0055B93F  a150eda800               mov      eax, dword ptr [0xa8ed50]
0055B944  8d70ff                   lea      esi, [eax - 1]
0055B947  85f6                     test     esi, esi
0055B949  7c1b                     jl       0x55b966
0055B94B  8b0d44eda800             mov      ecx, dword ptr [0xa8ed44]
0055B951  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B954  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B95A  84c0                     test     al, al
0055B95C  7405                     je       0x55b963
0055B95E  8b11                     mov      edx, dword ptr [ecx]
0055B960  ff525c                   call     dword ptr [edx + 0x5c]
0055B963  4e                       dec      esi
0055B964  79e5                     jns      0x55b94b
0055B966  a150eba800               mov      eax, dword ptr [0xa8eb50]
0055B96B  8d70ff                   lea      esi, [eax - 1]
0055B96E  85f6                     test     esi, esi
0055B970  7c1b                     jl       0x55b98d
0055B972  8b0d44eba800             mov      ecx, dword ptr [0xa8eb44]
0055B978  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B97B  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B981  84c0                     test     al, al
0055B983  7405                     je       0x55b98a
0055B985  8b11                     mov      edx, dword ptr [ecx]
0055B987  ff525c                   call     dword ptr [edx + 0x5c]
0055B98A  4e                       dec      esi
0055B98B  79e5                     jns      0x55b972
0055B98D  a1a0e3a800               mov      eax, dword ptr [0xa8e3a0]
0055B992  8d70ff                   lea      esi, [eax - 1]
0055B995  85f6                     test     esi, esi
0055B997  7c1b                     jl       0x55b9b4
0055B999  8b0d94e3a800             mov      ecx, dword ptr [0xa8e394]
0055B99F  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B9A2  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B9A8  84c0                     test     al, al
0055B9AA  7405                     je       0x55b9b1
0055B9AC  8b11                     mov      edx, dword ptr [ecx]
0055B9AE  ff525c                   call     dword ptr [edx + 0x5c]
0055B9B1  4e                       dec      esi
0055B9B2  79e5                     jns      0x55b999
0055B9B4  a1f83da800               mov      eax, dword ptr [0xa83df8]
0055B9B9  8d70ff                   lea      esi, [eax - 1]
0055B9BC  85f6                     test     esi, esi
0055B9BE  7c1b                     jl       0x55b9db
0055B9C0  8b0dec3da800             mov      ecx, dword ptr [0xa83dec]
0055B9C6  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B9C9  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B9CF  84c0                     test     al, al
0055B9D1  7405                     je       0x55b9d8
0055B9D3  8b11                     mov      edx, dword ptr [ecx]
0055B9D5  ff525c                   call     dword ptr [edx + 0x5c]
0055B9D8  4e                       dec      esi
0055B9D9  79e5                     jns      0x55b9c0
0055B9DB  a118418b00               mov      eax, dword ptr [0x8b4118]
0055B9E0  8d70ff                   lea      esi, [eax - 1]
0055B9E3  85f6                     test     esi, esi
0055B9E5  7c1b                     jl       0x55ba02
0055B9E7  8b0d0c418b00             mov      ecx, dword ptr [0x8b410c]
0055B9ED  8b0cb1                   mov      ecx, dword ptr [ecx + esi*4]
0055B9F0  8a8198000000             mov      al, byte ptr [ecx + 0x98]
0055B9F6  84c0                     test     al, al
0055B9F8  7405                     je       0x55b9ff
0055B9FA  8b11                     mov      edx, dword ptr [ecx]
0055B9FC  ff525c                   call     dword ptr [edx + 0x5c]
0055B9FF  4e                       dec      esi
