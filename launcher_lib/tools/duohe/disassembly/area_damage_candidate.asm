# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
00489280  55                       push     ebp
00489281  8bec                     mov      ebp, esp
00489283  83e4f8                   and      esp, 0xfffffff8
00489286  81ecd4000000             sub      esp, 0xd4
0048928C  53                       push     ebx
0048928D  56                       push     esi
0048928E  57                       push     edi
0048928F  33db                     xor      ebx, ebx
00489291  8bf9                     mov      edi, ecx
00489293  8bf2                     mov      esi, edx
00489295  53                       push     ebx
00489296  53                       push     ebx
00489297  8d4c2440                 lea      ecx, [esp + 0x40]
0048929B  8974242c                 mov      dword ptr [esp + 0x2c], esi
0048929F  897c2430                 mov      dword ptr [esp + 0x30], edi
004892A3  e8c81d0000               call     0x48b070
004892A8  3bf3                     cmp      esi, ebx
004892AA  c744243870517e00         mov      dword ptr [esp + 0x38], 0x7e5170
004892B2  c744244c0a000000         mov      dword ptr [esp + 0x4c], 0xa
004892BA  895c2448                 mov      dword ptr [esp + 0x48], ebx
004892BE  0f84f3110000             je       0x48a4b7
004892C4  a130b2a800               mov      eax, dword ptr [0xa8b230]
004892C9  f60020                   test     byte ptr [eax], 0x20
004892CC  0f85e5110000             jne      0x48a4b7
004892D2  8b750c                   mov      esi, dword ptr [ebp + 0xc]
004892D5  3bf3                     cmp      esi, ebx
004892D7  0f84da110000             je       0x48a4b7
004892DD  e900277a00               jmp      0xc2b9e2
004892E2  90                       nop      
004892E3  d80d24227e00             fmul     dword ptr [0x7e2224]
004892E9  e812cc3300               call     0x7c5f00
004892EE  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
004892F4  89442468                 mov      dword ptr [esp + 0x68], eax
004892F8  885c240f                 mov      byte ptr [esp + 0xf], bl
004892FC  3bb1ac0f0000             cmp      esi, dword ptr [ecx + 0xfac]
00489302  7505                     jne      0x489309
00489304  c644240f01               mov      byte ptr [esp + 0xf], 1
00489309  8b07                     mov      eax, dword ptr [edi]
0048930B  b9e8f78700               mov      ecx, 0x87f7e8
00489310  99                       cdq      
00489311  81e2ff000000             and      edx, 0xff
00489317  03c2                     add      eax, edx
00489319  c1f808                   sar      eax, 8
0048931C  6689442410               mov      word ptr [esp + 0x10], ax
00489321  8b4704                   mov      eax, dword ptr [edi + 4]
00489324  99                       cdq      
00489325  81e2ff000000             and      edx, 0xff
0048932B  03c2                     add      eax, edx
0048932D  c1f808                   sar      eax, 8
00489330  6689442412               mov      word ptr [esp + 0x12], ax
00489335  8b542410                 mov      edx, dword ptr [esp + 0x10]
00489339  8d442418                 lea      eax, [esp + 0x18]
0048933D  89542418                 mov      dword ptr [esp + 0x18], edx
00489341  50                       push     eax
00489342  e859c40d00               call     0x5657a0
00489347  d98624010000             fld      dword ptr [esi + 0x124]
0048934D  d81d68517e00             fcomp    dword ptr [0x7e5168]
00489353  89442420                 mov      dword ptr [esp + 0x20], eax
00489357  c644241e00               mov      byte ptr [esp + 0x1e], 0
0048935C  c644241f00               mov      byte ptr [esp + 0x1f], 0
00489361  c644241700               mov      byte ptr [esp + 0x17], 0
00489366  c644241d01               mov      byte ptr [esp + 0x1d], 1
0048936B  dfe0                     fnstsw   ax
0048936D  f6c441                   test     ah, 0x41
00489370  7505                     jne      0x489377
00489372  c644241d00               mov      byte ptr [esp + 0x1d], 0
00489377  0fbf4c2418               movsx    ecx, word ptr [esp + 0x18]
0048937C  0fbf54241a               movsx    edx, word ptr [esp + 0x1a]
00489381  c1e108                   shl      ecx, 8
00489384  81c180000000             add      ecx, 0x80
0048938A  8d842498000000           lea      eax, [esp + 0x98]
00489391  c1e208                   shl      edx, 8
00489394  898c2498000000           mov      dword ptr [esp + 0x98], ecx
0048939B  81c280000000             add      edx, 0x80
004893A1  50                       push     eax
004893A2  b9e8f78700               mov      ecx, 0x87f7e8
004893A7  899424a0000000           mov      dword ptr [esp + 0xa0], edx
004893AE  899c24a4000000           mov      dword ptr [esp + 0xa4], ebx
004893B5  e8c6ec0e00               call     0x578080
004893BA  e963297a00               jmp      0xc2bd22
004893BF  90                       nop      
004893C0  90                       nop      
004893C1  90                       nop      
004893C2  90                       nop      
004893C3  d98624010000             fld      dword ptr [esi + 0x124]
004893C9  e832cb3300               call     0x7c5f00
004893CE  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
004893D2  50                       push     eax
004893D3  51                       push     ecx
004893D4  b988788800               mov      ecx, 0x887888
004893D9  e86297f8ff               call     0x412b40
004893DE  b988788800               mov      ecx, 0x887888
004893E3  e8b8a3f8ff               call     0x4137a0
004893E8  8bd8                     mov      ebx, eax
004893EA  85db                     test     ebx, ebx
004893EC  0f846c010000             je       0x48955e
004893F2  8a8390000000             mov      al, byte ptr [ebx + 0x90]
004893F8  84c0                     test     al, al
004893FA  0f8447010000             je       0x489547
00489400  8a4374                   mov      al, byte ptr [ebx + 0x74]
00489403  84c0                     test     al, al
00489405  0f843c010000             je       0x489547
0048940B  8b436c                   mov      eax, dword ptr [ebx + 0x6c]
0048940E  85c0                     test     eax, eax
00489410  0f8e31010000             jle      0x489547
00489416  8db39c000000             lea      esi, [ebx + 0x9c]
0048941C  8bd6                     mov      edx, esi
0048941E  8b02                     mov      eax, dword ptr [edx]
00489420  8b4a04                   mov      ecx, dword ptr [edx + 4]
00489423  8b5208                   mov      edx, dword ptr [edx + 8]
00489426  89942484000000           mov      dword ptr [esp + 0x84], edx
0048942D  8b5708                   mov      edx, dword ptr [edi + 8]
00489430  2b942484000000           sub      edx, dword ptr [esp + 0x84]
00489437  52                       push     edx
00489438  8b5704                   mov      edx, dword ptr [edi + 4]
0048943B  2bd1                     sub      edx, ecx
0048943D  8b0f                     mov      ecx, dword ptr [edi]
0048943F  2bc8                     sub      ecx, eax
00489441  52                       push     edx
00489442  51                       push     ecx
00489443  8d4c2478                 lea      ecx, [esp + 0x78]
00489447  e8e42df9ff               call     0x41c230
0048944C  8b10                     mov      edx, dword ptr [eax]
0048944E  89942498000000           mov      dword ptr [esp + 0x98], edx
00489455  8b4804                   mov      ecx, dword ptr [eax + 4]
00489458  898c249c000000           mov      dword ptr [esp + 0x9c], ecx
0048945F  8d8c2498000000           lea      ecx, [esp + 0x98]
00489466  8b5008                   mov      edx, dword ptr [eax + 8]
00489469  899424a0000000           mov      dword ptr [esp + 0xa0], edx
00489470  e80b2ff9ff               call     0x41c380
00489475  3b442468                 cmp      eax, dword ptr [esp + 0x68]
00489479  0f8fc8000000             jg       0x489547
0048947F  8a4c241d                 mov      cl, byte ptr [esp + 0x1d]
00489483  84c9                     test     cl, cl
00489485  7422                     je       0x4894a9
00489487  83f855                   cmp      eax, 0x55
0048948A  7d1d                     jge      0x4894a9
0048948C  8b03                     mov      eax, dword ptr [ebx]
0048948E  8bcb                     mov      ecx, ebx
00489490  ff9060010000             call     dword ptr [eax + 0x160]
00489496  84c0                     test     al, al
00489498  740f                     je       0x4894a9
0048949A  8b83c4010000             mov      eax, dword ptr [ebx + 0x1c4]
004894A0  85c0                     test     eax, eax
004894A2  7505                     jne      0x4894a9
004894A4  c644241701               mov      byte ptr [esp + 0x17], 1
004894A9  6a08                     push     8
004894AB  e867f93300               call     0x7c8e17
004894B0  89442414                 mov      dword ptr [esp + 0x14], eax
004894B4  8918                     mov      dword ptr [eax], ebx
004894B6  8b06                     mov      eax, dword ptr [esi]
004894B8  8b4e04                   mov      ecx, dword ptr [esi + 4]
004894BB  8b7608                   mov      esi, dword ptr [esi + 8]
004894BE  8b5708                   mov      edx, dword ptr [edi + 8]
004894C1  83c404                   add      esp, 4
004894C4  2bd6                     sub      edx, esi
004894C6  52                       push     edx
004894C7  8b5704                   mov      edx, dword ptr [edi + 4]
004894CA  2bd1                     sub      edx, ecx
004894CC  8b0f                     mov      ecx, dword ptr [edi]
004894CE  2bc8                     sub      ecx, eax
004894D0  52                       push     edx
004894D1  51                       push     ecx
004894D2  8d4c245c                 lea      ecx, [esp + 0x5c]
004894D6  e8552df9ff               call     0x41c230
004894DB  8b10                     mov      edx, dword ptr [eax]
004894DD  8954245c                 mov      dword ptr [esp + 0x5c], edx
004894E1  8b4804                   mov      ecx, dword ptr [eax + 4]
004894E4  894c2460                 mov      dword ptr [esp + 0x60], ecx
004894E8  8d4c245c                 lea      ecx, [esp + 0x5c]
004894EC  8b5008                   mov      edx, dword ptr [eax + 8]
004894EF  89542464                 mov      dword ptr [esp + 0x64], edx
004894F3  e8882ef9ff               call     0x41c380
004894F8  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
004894FC  894104                   mov      dword ptr [ecx + 4], eax
004894FF  8b442440                 mov      eax, dword ptr [esp + 0x40]
00489503  39442448                 cmp      dword ptr [esp + 0x48], eax
00489507  7c28                     jl       0x489531
00489509  8a4c2445                 mov      cl, byte ptr [esp + 0x45]
0048950D  84c9                     test     cl, cl
0048950F  7504                     jne      0x489515
00489511  85c0                     test     eax, eax
00489513  7532                     jne      0x489547
00489515  8b4c244c                 mov      ecx, dword ptr [esp + 0x4c]
00489519  85c9                     test     ecx, ecx
0048951B  7e2a                     jle      0x489547
0048951D  8b542438                 mov      edx, dword ptr [esp + 0x38]
00489521  03c1                     add      eax, ecx
00489523  6a00                     push     0
00489525  50                       push     eax
00489526  8d4c2440                 lea      ecx, [esp + 0x40]
0048952A  ff5208                   call     dword ptr [edx + 8]
0048952D  84c0                     test     al, al
0048952F  7416                     je       0x489547
00489531  8b4c2448                 mov      ecx, dword ptr [esp + 0x48]
00489535  8b542410                 mov      edx, dword ptr [esp + 0x10]
00489539  8bc1                     mov      eax, ecx
0048953B  41                       inc      ecx
0048953C  894c2448                 mov      dword ptr [esp + 0x48], ecx
00489540  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
00489544  891481                   mov      dword ptr [ecx + eax*4], edx
00489547  b988788800               mov      ecx, 0x887888
0048954C  e84fa2f8ff               call     0x4137a0
00489551  8bd8                     mov      ebx, eax
00489553  85db                     test     ebx, ebx
00489555  0f8597feffff             jne      0x4893f2
0048955B  8b750c                   mov      esi, dword ptr [ebp + 0xc]
0048955E  8b442420                 mov      eax, dword ptr [esp + 0x20]
00489562  8b8840010000             mov      ecx, dword ptr [eax + 0x140]
00489568  f6c501                   test     ch, 1
0048956B  7425                     je       0x489592
0048956D  57                       push     edi
0048956E  b9e8f78700               mov      ecx, 0x87f7e8
00489573  e808eb0e00               call     0x578080
00489578  8bc8                     mov      ecx, eax
0048957A  a164e88900               mov      eax, dword ptr [0x89e864]
0048957F  99                       cdq      
00489580  2bc2                     sub      eax, edx
00489582  d1f8                     sar      eax, 1
00489584  03c8                     add      ecx, eax
00489586  8b4708                   mov      eax, dword ptr [edi + 8]
00489589  3bc1                     cmp      eax, ecx
0048958B  7e05                     jle      0x489592
0048958D  c644241e01               mov      byte ptr [esp + 0x1e], 1
00489592  d98624010000             fld      dword ptr [esi + 0x124]
00489598  dc0560517e00             fadd     qword ptr [0x7e5160]
0048959E  e85dc93300               call     0x7c5f00
004895A3  8b0c85006eba00           mov      ecx, dword ptr [eax*4 + 0xba6e00]
004895AA  8944242c                 mov      dword ptr [esp + 0x2c], eax
004895AE  85c9                     test     ecx, ecx
004895B0  c744241000000000         mov      dword ptr [esp + 0x10], 0
004895B8  0f8e1c040000             jle      0x4899da
004895BE  eb03                     jmp      0x4895c3
004895C0  8b750c                   mov      esi, dword ptr [ebp + 0xc]
004895C3  8b442410                 mov      eax, dword ptr [esp + 0x10]
004895C7  668b148590d4ab00         mov      dx, word ptr [eax*4 + 0xabd490]
004895CF  668b048592d4ab00         mov      ax, word ptr [eax*4 + 0xabd492]
004895D7  6603542418               add      dx, word ptr [esp + 0x18]
004895DC  660344241a               add      ax, word ptr [esp + 0x1a]
004895E1  6689542478               mov      word ptr [esp + 0x78], dx
004895E6  668944247a               mov      word ptr [esp + 0x7a], ax
004895EB  8b4c2478                 mov      ecx, dword ptr [esp + 0x78]
004895EF  8d942494000000           lea      edx, [esp + 0x94]
004895F6  898c2494000000           mov      dword ptr [esp + 0x94], ecx
004895FD  52                       push     edx
004895FE  b9e8f78700               mov      ecx, 0x87f7e8
00489603  e898c10d00               call     0x5657a0
00489608  e9b3eb7900               jmp      0xc281c0
0048960D  90                       nop      
0048960E  8b4344                   mov      eax, dword ptr [ebx + 0x44]
00489611  83f8ff                   cmp      eax, -1
00489614  0f84a5000000             je       0x4896bf
0048961A  8b0d843da800             mov      ecx, dword ptr [0xa83d84]
00489620  8b0481                   mov      eax, dword ptr [ecx + eax*4]
00489623  89842488000000           mov      dword ptr [esp + 0x88], eax
0048962A  8a88b1020000             mov      cl, byte ptr [eax + 0x2b1]
00489630  84c9                     test     cl, cl
00489632  743d                     je       0x489671
00489634  8a88a9020000             mov      cl, byte ptr [eax + 0x2a9]
0048963A  84c9                     test     cl, cl
0048963C  740a                     je       0x489648
0048963E  8a8e48010000             mov      cl, byte ptr [esi + 0x148]
00489644  84c9                     test     cl, cl
00489646  7429                     je       0x489671
00489648  8a4d10                   mov      cl, byte ptr [ebp + 0x10]
0048964B  84c9                     test     cl, cl
0048964D  7422                     je       0x489671
0048964F  b867666666               mov      eax, 0x66666667
00489654  8bcb                     mov      ecx, ebx
00489656  f76c2424                 imul     dword ptr [esp + 0x24]
0048965A  c1fa02                   sar      edx, 2
0048965D  8bc2                     mov      eax, edx
0048965F  c1e81f                   shr      eax, 0x1f
00489662  03d0                     add      edx, eax
00489664  52                       push     edx
00489665  e81674ffff               call     0x480a80
0048966A  8b842488000000           mov      eax, dword ptr [esp + 0x88]
00489671  8a88a8020000             mov      cl, byte ptr [eax + 0x2a8]
00489677  84c9                     test     cl, cl
00489679  7437                     je       0x4896b2
0048967B  8a8e45010000             mov      cl, byte ptr [esi + 0x145]
00489681  84c9                     test     cl, cl
00489683  7404                     je       0x489689
00489685  6aff                     push     -1
00489687  eb22                     jmp      0x4896ab
00489689  8a8e44010000             mov      cl, byte ptr [esi + 0x144]
0048968F  84c9                     test     cl, cl
00489691  7513                     jne      0x4896a6
00489693  8a8e47010000             mov      cl, byte ptr [esi + 0x147]
00489699  84c9                     test     cl, cl
0048969B  7415                     je       0x4896b2
0048969D  83b89c00000006           cmp      dword ptr [eax + 0x9c], 6
004896A4  750c                     jne      0x4896b2
004896A6  8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
004896AA  51                       push     ecx
004896AB  8bcb                     mov      ecx, ebx
004896AD  e8fe75ffff               call     0x480cb0
004896B2  837b44ff                 cmp      dword ptr [ebx + 0x44], -1
004896B6  7507                     jne      0x4896bf
004896B8  8bcb                     mov      ecx, ebx
004896BA  e8e13d2800               call     0x70d4a0
004896BF  8a44241e                 mov      al, byte ptr [esp + 0x1e]
004896C3  84c0                     test     al, al
004896C5  7408                     je       0x4896cf
004896C7  8bb3e8000000             mov      esi, dword ptr [ebx + 0xe8]
004896CD  eb06                     jmp      0x4896d5
004896CF  8bb3e4000000             mov      esi, dword ptr [ebx + 0xe4]
004896D5  85f6                     test     esi, esi
004896D7  0f84e1020000             je       0x4899be
004896DD  8b4d08                   mov      ecx, dword ptr [ebp + 8]
004896E0  3bf1                     cmp      esi, ecx
004896E2  751e                     jne      0x489702
004896E4  8b11                     mov      edx, dword ptr [ecx]
004896E6  ff9284000000             call     dword ptr [edx + 0x84]
004896EC  8a88a00c0000             mov      cl, byte ptr [eax + 0xca0]
004896F2  84c9                     test     cl, cl
004896F4  750c                     jne      0x489702
004896F6  8a44240f                 mov      al, byte ptr [esp + 0xf]
004896FA  84c0                     test     al, al
004896FC  0f84b1020000             je       0x4899b3
00489702  8a8690000000             mov      al, byte ptr [esi + 0x90]
00489708  84c0                     test     al, al
0048970A  0f84a3020000             je       0x4899b3
00489710  8b06                     mov      eax, dword ptr [esi]
00489712  8bce                     mov      ecx, esi
00489714  ff502c                   call     dword ptr [eax + 0x2c]
00489717  83f801                   cmp      eax, 1
0048971A  753f                     jne      0x48975b
0048971C  8b0d30b2a800             mov      ecx, dword ptr [0xa8b230]
00489722  8b01                     mov      eax, dword ptr [ecx]
00489724  f6c408                   test     ah, 8
00489727  7432                     je       0x48975b
00489729  8b16                     mov      edx, dword ptr [esi]
0048972B  8bce                     mov      ecx, esi
0048972D  ff9288000000             call     dword ptr [edx + 0x88]
00489733  8b1de0718800             mov      ebx, dword ptr [0x8871e0]
00489739  33c9                     xor      ecx, ecx
0048973B  8b934c0b0000             mov      edx, dword ptr [ebx + 0xb4c]
00489741  85d2                     test     edx, edx
00489743  7e16                     jle      0x48975b
00489745  8b9b400b0000             mov      ebx, dword ptr [ebx + 0xb40]
0048974B  3903                     cmp      dword ptr [ebx], eax
0048974D  0f8460020000             je       0x4899b3
00489753  41                       inc      ecx
00489754  83c304                   add      ebx, 4
00489757  3bca                     cmp      ecx, edx
00489759  7cf0                     jl       0x48974b
0048975B  6a08                     push     8
0048975D  e8b5f63300               call     0x7c8e17
00489762  8bd8                     mov      ebx, eax
00489764  83c404                   add      esp, 4
00489767  8bce                     mov      ecx, esi
00489769  8933                     mov      dword ptr [ebx], esi
0048976B  8b06                     mov      eax, dword ptr [esi]
0048976D  ff502c                   call     dword ptr [eax + 0x2c]
00489770  83f806                   cmp      eax, 6
00489773  0f852e010000             jne      0x4898a7
00489779  8b442410                 mov      eax, dword ptr [esp + 0x10]
0048977D  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
00489781  85c0                     test     eax, eax
00489783  0f85be000000             jne      0x489847
00489789  8b11                     mov      edx, dword ptr [ecx]
0048978B  8d842498000000           lea      eax, [esp + 0x98]
00489792  50                       push     eax
00489793  ff5248                   call     dword ptr [edx + 0x48]
00489796  8b4f08                   mov      ecx, dword ptr [edi + 8]
00489799  8b5008                   mov      edx, dword ptr [eax + 8]
0048979C  2bca                     sub      ecx, edx
0048979E  8b1570e88900             mov      edx, dword ptr [0x89e870]
004897A4  8d0412                   lea      eax, [edx + edx]
004897A7  3bc8                     cmp      ecx, eax
004897A9  0f8e8c000000             jle      0x48983b
004897AF  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
004897B3  8d442450                 lea      eax, [esp + 0x50]
004897B7  50                       push     eax
004897B8  8b11                     mov      edx, dword ptr [ecx]
004897BA  ff5248                   call     dword ptr [edx + 0x48]
004897BD  8b4f08                   mov      ecx, dword ptr [edi + 8]
004897C0  8b5008                   mov      edx, dword ptr [eax + 8]
004897C3  2bca                     sub      ecx, edx
004897C5  8b5704                   mov      edx, dword ptr [edi + 4]
004897C8  51                       push     ecx
004897C9  8b4804                   mov      ecx, dword ptr [eax + 4]
004897CC  2bd1                     sub      edx, ecx
004897CE  8b0f                     mov      ecx, dword ptr [edi]
004897D0  52                       push     edx
004897D1  8b10                     mov      edx, dword ptr [eax]
004897D3  2bca                     sub      ecx, edx
004897D5  51                       push     ecx
004897D6  8d8c24d4000000           lea      ecx, [esp + 0xd4]
004897DD  e84e2af9ff               call     0x41c230
004897E2  8b10                     mov      edx, dword ptr [eax]
004897E4  83ec08                   sub      esp, 8
004897E7  89542464                 mov      dword ptr [esp + 0x64], edx
004897EB  8b4804                   mov      ecx, dword ptr [eax + 4]
004897EE  db442464                 fild     dword ptr [esp + 0x64]
004897F2  8b5008                   mov      edx, dword ptr [eax + 8]
004897F5  894c2468                 mov      dword ptr [esp + 0x68], ecx
004897F9  db442468                 fild     dword ptr [esp + 0x68]
004897FD  8954246c                 mov      dword ptr [esp + 0x6c], edx
00489801  db44246c                 fild     dword ptr [esp + 0x6c]
00489805  d9c0                     fld      st(0)
00489807  d8c9                     fmul     st(1)
00489809  d9c2                     fld      st(2)
0048980B  d8cb                     fmul     st(3)
0048980D  dec1                     faddp    st(1)
0048980F  d9c3                     fld      st(3)
00489811  d8cc                     fmul     st(4)
00489813  dec1                     faddp    st(1)
00489815  dd1c24                   fstp     qword ptr [esp]
00489818  ddd8                     fstp     st(0)
0048981A  ddd8                     fstp     st(0)
0048981C  ddd8                     fstp     st(0)
0048981E  e81d140400               call     0x4cac40
00489823  83c408                   add      esp, 8
00489826  e8d5c63300               call     0x7c5f00
0048982B  8b0d70e88900             mov      ecx, dword ptr [0x89e870]
00489831  8d1409                   lea      edx, [ecx + ecx]
00489834  2bc2                     sub      eax, edx
00489836  e9ec000000               jmp      0x489927
0048983B  c7430400000000           mov      dword ptr [ebx + 4], 0
00489842  e9e3000000               jmp      0x48992a
00489847  8b01                     mov      eax, dword ptr [ecx]
00489849  8d9424d4000000           lea      edx, [esp + 0xd4]
00489850  52                       push     edx
00489851  ff5048                   call     dword ptr [eax + 0x48]
00489854  8b4f08                   mov      ecx, dword ptr [edi + 8]
00489857  8b5008                   mov      edx, dword ptr [eax + 8]
0048985A  2bca                     sub      ecx, edx
0048985C  8b5704                   mov      edx, dword ptr [edi + 4]
0048985F  51                       push     ecx
00489860  8b4804                   mov      ecx, dword ptr [eax + 4]
00489863  2bd1                     sub      edx, ecx
00489865  8b0f                     mov      ecx, dword ptr [edi]
00489867  52                       push     edx
00489868  8b10                     mov      edx, dword ptr [eax]
0048986A  2bca                     sub      ecx, edx
0048986C  51                       push     ecx
0048986D  8d8c24b0000000           lea      ecx, [esp + 0xb0]
00489874  e8b729f9ff               call     0x41c230
00489879  8b10                     mov      edx, dword ptr [eax]
0048987B  8954247c                 mov      dword ptr [esp + 0x7c], edx
0048987F  8b4804                   mov      ecx, dword ptr [eax + 4]
00489882  db44247c                 fild     dword ptr [esp + 0x7c]
00489886  8b5008                   mov      edx, dword ptr [eax + 8]
00489889  898c2480000000           mov      dword ptr [esp + 0x80], ecx
00489890  db842480000000           fild     dword ptr [esp + 0x80]
00489897  89942484000000           mov      dword ptr [esp + 0x84], edx
0048989E  db842484000000           fild     dword ptr [esp + 0x84]
004898A5  eb57                     jmp      0x4898fe
004898A7  8b06                     mov      eax, dword ptr [esi]
004898A9  8d8c24b0000000           lea      ecx, [esp + 0xb0]
004898B0  51                       push     ecx
004898B1  8bce                     mov      ecx, esi
004898B3  ff90a4000000             call     dword ptr [eax + 0xa4]
004898B9  8b5708                   mov      edx, dword ptr [edi + 8]
004898BC  8b4808                   mov      ecx, dword ptr [eax + 8]
004898BF  2bd1                     sub      edx, ecx
004898C1  8b4f04                   mov      ecx, dword ptr [edi + 4]
004898C4  52                       push     edx
004898C5  8b5004                   mov      edx, dword ptr [eax + 4]
004898C8  2bca                     sub      ecx, edx
004898CA  8b17                     mov      edx, dword ptr [edi]
004898CC  51                       push     ecx
004898CD  8b08                     mov      ecx, dword ptr [eax]
004898CF  2bd1                     sub      edx, ecx
004898D1  8d8c24c4000000           lea      ecx, [esp + 0xc4]
004898D8  52                       push     edx
004898D9  e85229f9ff               call     0x41c230
004898DE  8b08                     mov      ecx, dword ptr [eax]
004898E0  894c246c                 mov      dword ptr [esp + 0x6c], ecx
004898E4  8b5004                   mov      edx, dword ptr [eax + 4]
004898E7  db44246c                 fild     dword ptr [esp + 0x6c]
004898EB  8b4008                   mov      eax, dword ptr [eax + 8]
004898EE  89542470                 mov      dword ptr [esp + 0x70], edx
004898F2  db442470                 fild     dword ptr [esp + 0x70]
004898F6  89442474                 mov      dword ptr [esp + 0x74], eax
004898FA  db442474                 fild     dword ptr [esp + 0x74]
004898FE  d9c0                     fld      st(0)
00489900  d8c9                     fmul     st(1)
00489902  d9c2                     fld      st(2)
00489904  d8cb                     fmul     st(3)
00489906  83ec08                   sub      esp, 8
00489909  dec1                     faddp    st(1)
0048990B  d9c3                     fld      st(3)
0048990D  d8cc                     fmul     st(4)
0048990F  dec1                     faddp    st(1)
00489911  dd1c24                   fstp     qword ptr [esp]
00489914  ddd8                     fstp     st(0)
00489916  ddd8                     fstp     st(0)
00489918  ddd8                     fstp     st(0)
0048991A  e821130400               call     0x4cac40
0048991F  83c408                   add      esp, 8
00489922  e8d9c53300               call     0x7c5f00
00489927  894304                   mov      dword ptr [ebx + 4], eax
0048992A  8a44241d                 mov      al, byte ptr [esp + 0x1d]
0048992E  84c0                     test     al, al
00489930  743b                     je       0x48996d
00489932  8b442410                 mov      eax, dword ptr [esp + 0x10]
00489936  85c0                     test     eax, eax
00489938  7533                     jne      0x48996d
0048993A  85f6                     test     esi, esi
0048993C  742f                     je       0x48996d
0048993E  8a4e14                   mov      cl, byte ptr [esi + 0x14]
00489941  80e101                   and      cl, 1
00489944  884c2437                 mov      byte ptr [esp + 0x37], cl
00489948  7423                     je       0x48996d
0048994A  8b16                     mov      edx, dword ptr [esi]
0048994C  8bce                     mov      ecx, esi
0048994E  ff9260010000             call     dword ptr [edx + 0x160]
00489954  84c0                     test     al, al
00489956  7415                     je       0x48996d
00489958  8b86c4010000             mov      eax, dword ptr [esi + 0x1c4]
0048995E  85c0                     test     eax, eax
00489960  750b                     jne      0x48996d
00489962  837b0455                 cmp      dword ptr [ebx + 4], 0x55
00489966  7d05                     jge      0x48996d
00489968  c644241701               mov      byte ptr [esp + 0x17], 1
0048996D  8b4c2440                 mov      ecx, dword ptr [esp + 0x40]
00489971  8b442448                 mov      eax, dword ptr [esp + 0x48]
00489975  3bc1                     cmp      eax, ecx
00489977  7c28                     jl       0x4899a1
00489979  8a442445                 mov      al, byte ptr [esp + 0x45]
0048997D  84c0                     test     al, al
0048997F  7504                     jne      0x489985
00489981  85c9                     test     ecx, ecx
00489983  752e                     jne      0x4899b3
00489985  8b44244c                 mov      eax, dword ptr [esp + 0x4c]
00489989  85c0                     test     eax, eax
0048998B  7e26                     jle      0x4899b3
0048998D  03c8                     add      ecx, eax
0048998F  8b442438                 mov      eax, dword ptr [esp + 0x38]
00489993  6a00                     push     0
00489995  51                       push     ecx
00489996  8d4c2440                 lea      ecx, [esp + 0x40]
0048999A  ff5008                   call     dword ptr [eax + 8]
0048999D  84c0                     test     al, al
0048999F  7412                     je       0x4899b3
004899A1  8b4c2448                 mov      ecx, dword ptr [esp + 0x48]
004899A5  8bc1                     mov      eax, ecx
004899A7  41                       inc      ecx
004899A8  894c2448                 mov      dword ptr [esp + 0x48], ecx
004899AC  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
004899B0  891c81                   mov      dword ptr [ecx + eax*4], ebx
004899B3  8b7630                   mov      esi, dword ptr [esi + 0x30]
004899B6  85f6                     test     esi, esi
004899B8  0f851ffdffff             jne      0x4896dd
004899BE  8b54242c                 mov      edx, dword ptr [esp + 0x2c]
004899C2  8b442410                 mov      eax, dword ptr [esp + 0x10]
004899C6  40                       inc      eax
004899C7  8b0c95006eba00           mov      ecx, dword ptr [edx*4 + 0xba6e00]
004899CE  89442410                 mov      dword ptr [esp + 0x10], eax
004899D2  3bc1                     cmp      eax, ecx
004899D4  0f8ce6fbffff             jl       0x4895c0
004899DA  8b4c2448                 mov      ecx, dword ptr [esp + 0x48]
004899DE  8b5d14                   mov      ebx, dword ptr [ebp + 0x14]
004899E1  85c9                     test     ecx, ecx
004899E3  c744241000000000         mov      dword ptr [esp + 0x10], 0
004899EB  0f8ee5000000             jle      0x489ad6
004899F1  8b44243c                 mov      eax, dword ptr [esp + 0x3c]
004899F5  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
004899F9  8b0488                   mov      eax, dword ptr [eax + ecx*4]
004899FC  8b30                     mov      esi, dword ptr [eax]
004899FE  8b7804                   mov      edi, dword ptr [eax + 4]
00489A01  8a8690000000             mov      al, byte ptr [esi + 0x90]
00489A07  84c0                     test     al, al
00489A09  0f84b2000000             je       0x489ac1
00489A0F  8b16                     mov      edx, dword ptr [esi]
00489A11  8bce                     mov      ecx, esi
00489A13  ff522c                   call     dword ptr [edx + 0x2c]
00489A16  83f806                   cmp      eax, 6
00489A19  7514                     jne      0x489a2f
00489A1B  8b8620050000             mov      eax, dword ptr [esi + 0x520]
00489A21  8a8801170000             mov      cl, byte ptr [eax + 0x1701]
00489A27  84c9                     test     cl, cl
00489A29  0f8592000000             jne      0x489ac1
00489A2F  8a442417                 mov      al, byte ptr [esp + 0x17]
00489A33  84c0                     test     al, al
00489A35  7422                     je       0x489a59
00489A37  85f6                     test     esi, esi
00489A39  0f8482000000             je       0x489ac1
00489A3F  8a4e14                   mov      cl, byte ptr [esi + 0x14]
00489A42  80e101                   and      cl, 1
00489A45  884c2437                 mov      byte ptr [esp + 0x37], cl
00489A49  7476                     je       0x489ac1
00489A4B  8b16                     mov      edx, dword ptr [esi]
00489A4D  8bce                     mov      ecx, esi
00489A4F  ff9260010000             call     dword ptr [edx + 0x160]
00489A55  84c0                     test     al, al
00489A57  7468                     je       0x489ac1
00489A59  8b06                     mov      eax, dword ptr [esi]
00489A5B  8bce                     mov      ecx, esi
00489A5D  ff502c                   call     dword ptr [eax + 0x2c]
00489A60  83f802                   cmp      eax, 2
00489A63  7514                     jne      0x489a79
00489A65  8b16                     mov      edx, dword ptr [esi]
00489A67  8bce                     mov      ecx, esi
00489A69  ff5254                   call     dword ptr [edx + 0x54]
00489A6C  84c0                     test     al, al
00489A6E  7409                     je       0x489a79
00489A70  8bc7                     mov      eax, edi
00489A72  99                       cdq      
00489A73  2bc2                     sub      eax, edx
00489A75  d1f8                     sar      eax, 1
00489A77  8bf8                     mov      edi, eax
00489A79  8b466c                   mov      eax, dword ptr [esi + 0x6c]
00489A7C  85c0                     test     eax, eax
00489A7E  7e41                     jle      0x489ac1
00489A80  8a4674                   mov      al, byte ptr [esi + 0x74]
00489A83  84c0                     test     al, al
00489A85  743a                     je       0x489ac1
00489A87  8a8681000000             mov      al, byte ptr [esi + 0x81]
00489A8D  84c0                     test     al, al
00489A8F  7530                     jne      0x489ac1
00489A91  3b7c2468                 cmp      edi, dword ptr [esp + 0x68]
00489A95  7f2a                     jg       0x489ac1
00489A97  8b442424                 mov      eax, dword ptr [esp + 0x24]
00489A9B  8b4d0c                   mov      ecx, dword ptr [ebp + 0xc]
00489A9E  8b16                     mov      edx, dword ptr [esi]
00489AA0  8944242c                 mov      dword ptr [esp + 0x2c], eax
00489AA4  8b4508                   mov      eax, dword ptr [ebp + 8]
00489AA7  53                       push     ebx
00489AA8  6a00                     push     0
00489AAA  6a00                     push     0
00489AAC  50                       push     eax
00489AAD  51                       push     ecx
00489AAE  8d442440                 lea      eax, [esp + 0x40]
00489AB2  57                       push     edi
00489AB3  50                       push     eax
00489AB4  8bce                     mov      ecx, esi
00489AB6  ff926c010000             call     dword ptr [edx + 0x16c]
00489ABC  c644241f01               mov      byte ptr [esp + 0x1f], 1
00489AC1  8b442410                 mov      eax, dword ptr [esp + 0x10]
00489AC5  8b4c2448                 mov      ecx, dword ptr [esp + 0x48]
00489AC9  40                       inc      eax
00489ACA  3bc1                     cmp      eax, ecx
00489ACC  89442410                 mov      dword ptr [esp + 0x10], eax
00489AD0  0f8c1bffffff             jl       0x4899f1
00489AD6  33f6                     xor      esi, esi
00489AD8  85c9                     test     ecx, ecx
00489ADA  7e19                     jle      0x489af5
00489ADC  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
00489AE0  8b14b1                   mov      edx, dword ptr [ecx + esi*4]
00489AE3  52                       push     edx
00489AE4  e854f03300               call     0x7c8b3d
00489AE9  8b44244c                 mov      eax, dword ptr [esp + 0x4c]
00489AED  83c404                   add      esp, 4
00489AF0  46                       inc      esi
00489AF1  3bf0                     cmp      esi, eax
00489AF3  7ce7                     jl       0x489adc
00489AF5  8b442438                 mov      eax, dword ptr [esp + 0x38]
00489AF9  8b742440                 mov      esi, dword ptr [esp + 0x40]
00489AFD  8d4c2438                 lea      ecx, [esp + 0x38]
00489B01  ff500c                   call     dword ptr [eax + 0xc]
00489B04  8b542438                 mov      edx, dword ptr [esp + 0x38]
00489B08  8d4c2438                 lea      ecx, [esp + 0x38]
00489B0C  6a00                     push     0
00489B0E  56                       push     esi
00489B0F  ff5208                   call     dword ptr [edx + 8]
00489B12  8a442417                 mov      al, byte ptr [esp + 0x17]
00489B16  84c0                     test     al, al
00489B18  742f                     je       0x489b49
00489B1A  8b44243c                 mov      eax, dword ptr [esp + 0x3c]
00489B1E  c744243844517e00         mov      dword ptr [esp + 0x38], 0x7e5144
00489B26  85c0                     test     eax, eax
00489B28  7411                     je       0x489b3b
00489B2A  8a4c2445                 mov      cl, byte ptr [esp + 0x45]
00489B2E  84c9                     test     cl, cl
00489B30  7409                     je       0x489b3b
00489B32  50                       push     eax
00489B33  e805f03300               call     0x7c8b3d
00489B38  83c404                   add      esp, 4
00489B3B  b802000000               mov      eax, 2
00489B40  5f                       pop      edi
00489B41  5e                       pop      esi
00489B42  5b                       pop      ebx
00489B43  8be5                     mov      esp, ebp
00489B45  5d                       pop      ebp
00489B46  c21000                   ret      0x10
00489B49  db442424                 fild     dword ptr [esp + 0x24]
00489B4D  dc0d08387e00             fmul     qword ptr [0x7e3808]
00489B53  dc15c83c7e00             fcom     qword ptr [0x7e3cc8]
00489B59  dfe0                     fnstsw   ax
00489B5B  f6c401                   test     ah, 1
00489B5E  7409                     je       0x489b69
00489B60  dd9c2488000000           fstp     qword ptr [esp + 0x88]
00489B67  eb18                     jmp      0x489b81
00489B69  ddd8                     fstp     st(0)
00489B6B  c784248800000000000000   mov      dword ptr [esp + 0x88], 0
00489B76  c784248c00000000001040   mov      dword ptr [esp + 0x8c], 0x40100000
00489B81  8b5d0c                   mov      ebx, dword ptr [ebp + 0xc]
00489B84  8a834e010000             mov      al, byte ptr [ebx + 0x14e]
00489B8A  84c0                     test     al, al
00489B8C  0f84f5020000             je       0x489e87
00489B92  dd842488000000           fld      qword ptr [esp + 0x88]
00489B99  dc1d38517e00             fcomp    qword ptr [0x7e5138]
00489B9F  dfe0                     fnstsw   ax
00489BA1  f6c441                   test     ah, 0x41
00489BA4  0f85dd020000             jne      0x489e87
00489BAA  0fbf442418               movsx    eax, word ptr [esp + 0x18]
00489BAF  8d70fd                   lea      esi, [eax - 3]
00489BB2  83c003                   add      eax, 3
00489BB5  3bf0                     cmp      esi, eax
00489BB7  89742410                 mov      dword ptr [esp + 0x10], esi
00489BBB  0f8fc6020000             jg       0x489e87
00489BC1  0fbf44241a               movsx    eax, word ptr [esp + 0x1a]
00489BC6  8d58fd                   lea      ebx, [eax - 3]
00489BC9  83c003                   add      eax, 3
00489BCC  3bd8                     cmp      ebx, eax
00489BCE  899c2494000000           mov      dword ptr [esp + 0x94], ebx
00489BD5  0f8f94020000             jg       0x489e6f
00489BDB  8a44241e                 mov      al, byte ptr [esp + 0x1e]
00489BDF  84c0                     test     al, al
00489BE1  8bc6                     mov      eax, esi
00489BE3  7423                     je       0x489c08
00489BE5  6689442468               mov      word ptr [esp + 0x68], ax
00489BEA  8bc3                     mov      eax, ebx
00489BEC  668944246a               mov      word ptr [esp + 0x6a], ax
00489BF1  8d442468                 lea      eax, [esp + 0x68]
00489BF5  50                       push     eax
00489BF6  b9e8f78700               mov      ecx, 0x87f7e8
00489BFB  e8a0bb0d00               call     0x5657a0
00489C00  8b80e8000000             mov      eax, dword ptr [eax + 0xe8]
00489C06  eb21                     jmp      0x489c29
00489C08  8d4c2478                 lea      ecx, [esp + 0x78]
00489C0C  6689442478               mov      word ptr [esp + 0x78], ax
00489C11  8bc3                     mov      eax, ebx
00489C13  51                       push     ecx
00489C14  b9e8f78700               mov      ecx, 0x87f7e8
00489C19  668944247e               mov      word ptr [esp + 0x7e], ax
00489C1E  e87dbb0d00               call     0x5657a0
00489C23  8b80e4000000             mov      eax, dword ptr [eax + 0xe4]
00489C29  8bf8                     mov      edi, eax
00489C2B  85ff                     test     edi, edi
00489C2D  897c2420                 mov      dword ptr [esp + 0x20], edi
00489C31  0f8420020000             je       0x489e57
00489C37  8bcf                     mov      ecx, edi
00489C39  e83241f8ff               call     0x40dd70
00489C3E  8bf0                     mov      esi, eax
00489C40  85f6                     test     esi, esi
00489C42  0f84fc010000             je       0x489e44
00489C48  8b442410                 mov      eax, dword ptr [esp + 0x10]
00489C4C  663b442418               cmp      ax, word ptr [esp + 0x18]
00489C51  0f85bb010000             jne      0x489e12
00489C57  8bc3                     mov      eax, ebx
00489C59  663b44241a               cmp      ax, word ptr [esp + 0x1a]
00489C5E  0f85ae010000             jne      0x489e12
00489C64  8b4508                   mov      eax, dword ptr [ebp + 8]
00489C67  85c0                     test     eax, eax
00489C69  0f84a3010000             je       0x489e12
00489C6F  8d969c000000             lea      edx, [esi + 0x9c]
00489C75  059c000000               add      eax, 0x9c
00489C7A  83ec08                   sub      esp, 8
00489C7D  8b3a                     mov      edi, dword ptr [edx]
00489C7F  897c2474                 mov      dword ptr [esp + 0x74], edi
00489C83  8b5a04                   mov      ebx, dword ptr [edx + 4]
00489C86  895c2478                 mov      dword ptr [esp + 0x78], ebx
00489C8A  8b4a08                   mov      ecx, dword ptr [edx + 8]
00489C8D  8bd0                     mov      edx, eax
00489C8F  894c247c                 mov      dword ptr [esp + 0x7c], ecx
00489C93  8b02                     mov      eax, dword ptr [edx]
00489C95  2bc7                     sub      eax, edi
00489C97  8b7c247c                 mov      edi, dword ptr [esp + 0x7c]
00489C9B  8b4a04                   mov      ecx, dword ptr [edx + 4]
00489C9E  89442434                 mov      dword ptr [esp + 0x34], eax
00489CA2  db442434                 fild     dword ptr [esp + 0x34]
00489CA6  8b5208                   mov      edx, dword ptr [edx + 8]
00489CA9  2bcb                     sub      ecx, ebx
00489CAB  894c2434                 mov      dword ptr [esp + 0x34], ecx
00489CAF  2bd7                     sub      edx, edi
00489CB1  d95c2458                 fstp     dword ptr [esp + 0x58]
00489CB5  db442434                 fild     dword ptr [esp + 0x34]
00489CB9  89542434                 mov      dword ptr [esp + 0x34], edx
00489CBD  d95c245c                 fstp     dword ptr [esp + 0x5c]
00489CC1  db442434                 fild     dword ptr [esp + 0x34]
00489CC5  d95c2460                 fstp     dword ptr [esp + 0x60]
00489CC9  d9442458                 fld      dword ptr [esp + 0x58]
00489CCD  d84c2458                 fmul     dword ptr [esp + 0x58]
00489CD1  d944245c                 fld      dword ptr [esp + 0x5c]
00489CD5  d84c245c                 fmul     dword ptr [esp + 0x5c]
00489CD9  dec1                     faddp    st(1)
00489CDB  d9442460                 fld      dword ptr [esp + 0x60]
00489CDF  d84c2460                 fmul     dword ptr [esp + 0x60]
00489CE3  dec1                     faddp    st(1)
00489CE5  dd1c24                   fstp     qword ptr [esp]
00489CE8  e8530f0400               call     0x4cac40
00489CED  dc1500287e00             fcom     qword ptr [0x7e2800]
00489CF3  83c408                   add      esp, 8
00489CF6  dfe0                     fnstsw   ax
00489CF8  f6c440                   test     ah, 0x40
00489CFB  7547                     jne      0x489d44
00489CFD  d9442450                 fld      dword ptr [esp + 0x50]
00489D01  d8f1                     fdiv     st(1)
00489D03  d99c2498000000           fstp     dword ptr [esp + 0x98]
00489D0A  d9442454                 fld      dword ptr [esp + 0x54]
00489D0E  d8f1                     fdiv     st(1)
00489D10  8b842498000000           mov      eax, dword ptr [esp + 0x98]
00489D17  8944247c                 mov      dword ptr [esp + 0x7c], eax
00489D1B  d99c249c000000           fstp     dword ptr [esp + 0x9c]
00489D22  8b8c249c000000           mov      ecx, dword ptr [esp + 0x9c]
00489D29  d87c2458                 fdivr    dword ptr [esp + 0x58]
00489D2D  898c2480000000           mov      dword ptr [esp + 0x80], ecx
00489D34  d99c24a0000000           fstp     dword ptr [esp + 0xa0]
00489D3B  8b9424a0000000           mov      edx, dword ptr [esp + 0xa0]
00489D42  eb19                     jmp      0x489d5d
00489D44  8b442450                 mov      eax, dword ptr [esp + 0x50]
00489D48  8b4c2454                 mov      ecx, dword ptr [esp + 0x54]
00489D4C  8b542458                 mov      edx, dword ptr [esp + 0x58]
00489D50  8944247c                 mov      dword ptr [esp + 0x7c], eax
00489D54  ddd8                     fstp     st(0)
00489D56  898c2480000000           mov      dword ptr [esp + 0x80], ecx
00489D5D  d944247c                 fld      dword ptr [esp + 0x7c]
00489D61  d80db8377e00             fmul     dword ptr [0x7e37b8]
00489D67  89942484000000           mov      dword ptr [esp + 0x84], edx
00489D6E  d95c245c                 fstp     dword ptr [esp + 0x5c]
00489D72  d9842480000000           fld      dword ptr [esp + 0x80]
00489D79  d80db8377e00             fmul     dword ptr [0x7e37b8]
00489D7F  8b44245c                 mov      eax, dword ptr [esp + 0x5c]
00489D83  89442450                 mov      dword ptr [esp + 0x50], eax
00489D87  d95c2460                 fstp     dword ptr [esp + 0x60]
00489D8B  d9842484000000           fld      dword ptr [esp + 0x84]
00489D92  d80db8377e00             fmul     dword ptr [0x7e37b8]
00489D98  8b4c2460                 mov      ecx, dword ptr [esp + 0x60]
00489D9C  894c2454                 mov      dword ptr [esp + 0x54], ecx
00489DA0  d95c2464                 fstp     dword ptr [esp + 0x64]
00489DA4  8b542464                 mov      edx, dword ptr [esp + 0x64]
00489DA8  d944245c                 fld      dword ptr [esp + 0x5c]
00489DAC  89542458                 mov      dword ptr [esp + 0x58], edx
00489DB0  e84bc13300               call     0x7c5f00
00489DB5  d9442460                 fld      dword ptr [esp + 0x60]
00489DB9  8bf8                     mov      edi, eax
00489DBB  e840c13300               call     0x7c5f00
00489DC0  d9442464                 fld      dword ptr [esp + 0x64]
00489DC4  8bd8                     mov      ebx, eax
00489DC6  e835c13300               call     0x7c5f00
00489DCB  8b4c246c                 mov      ecx, dword ptr [esp + 0x6c]
00489DCF  8b542470                 mov      edx, dword ptr [esp + 0x70]
00489DD3  dd842488000000           fld      qword ptr [esp + 0x88]
00489DDA  03cf                     add      ecx, edi
00489DDC  6a00                     push     0
00489DDE  894c2470                 mov      dword ptr [esp + 0x70], ecx
00489DE2  8b4c2478                 mov      ecx, dword ptr [esp + 0x78]
00489DE6  03c8                     add      ecx, eax
00489DE8  8b06                     mov      eax, dword ptr [esi]
00489DEA  51                       push     ecx
00489DEB  894c247c                 mov      dword ptr [esp + 0x7c], ecx
00489DEF  8d4c2474                 lea      ecx, [esp + 0x74]
00489DF3  03d3                     add      edx, ebx
00489DF5  d91c24                   fstp     dword ptr [esp]
00489DF8  51                       push     ecx
00489DF9  8bce                     mov      ecx, esi
00489DFB  8954247c                 mov      dword ptr [esp + 0x7c], edx
00489DFF  ff90d8030000             call     dword ptr [eax + 0x3d8]
00489E05  8b9c2494000000           mov      ebx, dword ptr [esp + 0x94]
00489E0C  8b7c2420                 mov      edi, dword ptr [esp + 0x20]
00489E10  eb32                     jmp      0x489e44
00489E12  8b550c                   mov      edx, dword ptr [ebp + 0xc]
00489E15  d98224010000             fld      dword ptr [edx + 0x124]
00489E1B  d81d48177e00             fcomp    dword ptr [0x7e1748]
00489E21  dfe0                     fnstsw   ax
00489E23  f6c441                   test     ah, 0x41
00489E26  751c                     jne      0x489e44
00489E28  dd842488000000           fld      qword ptr [esp + 0x88]
00489E2F  8b06                     mov      eax, dword ptr [esi]
00489E31  6a00                     push     0
00489E33  51                       push     ecx
00489E34  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
00489E38  d91c24                   fstp     dword ptr [esp]
00489E3B  51                       push     ecx
00489E3C  8bce                     mov      ecx, esi
00489E3E  ff90d8030000             call     dword ptr [eax + 0x3d8]
00489E44  8b7f30                   mov      edi, dword ptr [edi + 0x30]
00489E47  85ff                     test     edi, edi
00489E49  897c2420                 mov      dword ptr [esp + 0x20], edi
00489E4D  0f85e4fdffff             jne      0x489c37
00489E53  8b742410                 mov      esi, dword ptr [esp + 0x10]
00489E57  0fbf54241a               movsx    edx, word ptr [esp + 0x1a]
00489E5C  43                       inc      ebx
00489E5D  83c203                   add      edx, 3
00489E60  3bda                     cmp      ebx, edx
00489E62  899c2494000000           mov      dword ptr [esp + 0x94], ebx
00489E69  0f8e6cfdffff             jle      0x489bdb
00489E6F  0fbf442418               movsx    eax, word ptr [esp + 0x18]
00489E74  46                       inc      esi
00489E75  83c003                   add      eax, 3
00489E78  3bf0                     cmp      esi, eax
00489E7A  89742410                 mov      dword ptr [esp + 0x10], esi
00489E7E  0f8e3dfdffff             jle      0x489bc1
00489E84  8b5d0c                   mov      ebx, dword ptr [ebp + 0xc]
00489E87  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
00489E8D  8d542418                 lea      edx, [esp + 0x18]
00489E91  52                       push     edx
00489E92  8bb9f00f0000             mov      edi, dword ptr [ecx + 0xff0]
00489E98  b9e8f78700               mov      ecx, 0x87f7e8
00489E9D  3bdf                     cmp      ebx, edi
00489E9F  0f94442413               sete     byte ptr [esp + 0x13]
00489EA4  e8f7b80d00               call     0x5657a0
00489EA9  8bf8                     mov      edi, eax
00489EAB  a130b2a800               mov      eax, dword ptr [0xa8b230]
00489EB0  8b08                     mov      ecx, dword ptr [eax]
00489EB2  f6c580                   test     ch, 0x80
00489EB5  0f8409040000             je       0x48a2c4
00489EBB  8a8344010000             mov      al, byte ptr [ebx + 0x144]
00489EC1  84c0                     test     al, al
00489EC3  0f84fb030000             je       0x48a2c4
00489EC9  8b7738                   mov      esi, dword ptr [edi + 0x38]
00489ECC  8b1d280eaa00             mov      ebx, dword ptr [0xaa0e28]
00489ED2  8b8740010000             mov      eax, dword ptr [edi + 0x140]
00489ED8  2bf3                     sub      esi, ebx
00489EDA  46                       inc      esi
00489EDB  c744241000000000         mov      dword ptr [esp + 0x10], 0
00489EE3  f6c401                   test     ah, 1
00489EE6  743f                     je       0x489f27
00489EE8  a880                     test     al, 0x80
00489EEA  740d                     je       0x489ef9
00489EEC  8b4f24                   mov      ecx, dword ptr [edi + 0x24]
00489EEF  8d54242c                 lea      edx, [esp + 0x2c]
00489EF3  894c242c                 mov      dword ptr [esp + 0x2c], ecx
00489EF7  eb0e                     jmp      0x489f07
00489EF9  8b472c                   mov      eax, dword ptr [edi + 0x2c]
00489EFC  8d54242c                 lea      edx, [esp + 0x2c]
00489F00  8b4824                   mov      ecx, dword ptr [eax + 0x24]
00489F03  894c242c                 mov      dword ptr [esp + 0x2c], ecx
00489F07  52                       push     edx
00489F08  b9e8f78700               mov      ecx, 0x87f7e8
00489F0D  e88eb80d00               call     0x5657a0
00489F12  85c0                     test     eax, eax
00489F14  89442410                 mov      dword ptr [esp + 0x10], eax
00489F18  740d                     je       0x489f27
00489F1A  8b4044                   mov      eax, dword ptr [eax + 0x44]
00489F1D  83f818                   cmp      eax, 0x18
00489F20  7449                     je       0x489f6b
00489F22  83f819                   cmp      eax, 0x19
00489F25  7444                     je       0x489f6b
00489F27  8b1d30adab00             mov      ebx, dword ptr [0xabad30]
00489F2D  3bf3                     cmp      esi, ebx
00489F2F  7440                     je       0x489f71
00489F31  8d4301                   lea      eax, [ebx + 1]
00489F34  3bf0                     cmp      esi, eax
00489F36  7439                     je       0x489f71
00489F38  8d4b02                   lea      ecx, [ebx + 2]
00489F3B  3bf1                     cmp      esi, ecx
00489F3D  7432                     je       0x489f71
00489F3F  8d5303                   lea      edx, [ebx + 3]
00489F42  3bf2                     cmp      esi, edx
00489F44  742b                     je       0x489f71
00489F46  8b152810aa00             mov      edx, dword ptr [0xaa1028]
00489F4C  3bf2                     cmp      esi, edx
00489F4E  7427                     je       0x489f77
00489F50  8d4201                   lea      eax, [edx + 1]
00489F53  3bf0                     cmp      esi, eax
00489F55  7420                     je       0x489f77
00489F57  8d4a02                   lea      ecx, [edx + 2]
00489F5A  3bf1                     cmp      esi, ecx
00489F5C  7419                     je       0x489f77
00489F5E  8d4203                   lea      eax, [edx + 3]
00489F61  3bf0                     cmp      esi, eax
00489F63  0f853c010000             jne      0x48a0a5
00489F69  eb0c                     jmp      0x489f77
00489F6B  8b1d30adab00             mov      ebx, dword ptr [0xabad30]
00489F71  8b152810aa00             mov      edx, dword ptr [0xaa1028]
00489F77  8b8740010000             mov      eax, dword ptr [edi + 0x140]
00489F7D  f6c401                   test     ah, 1
00489F80  7440                     je       0x489fc2
00489F82  0fbe871b010000           movsx    eax, byte ptr [edi + 0x11b]
00489F89  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
00489F8D  8d7001                   lea      esi, [eax + 1]
00489F90  0faf3570e88900           imul     esi, dword ptr [0x89e870]
00489F97  033564e88900             add      esi, dword ptr [0x89e864]
00489F9D  8b4908                   mov      ecx, dword ptr [ecx + 8]
00489FA0  3bce                     cmp      ecx, esi
00489FA2  0f8ffd000000             jg       0x48a0a5
00489FA8  83c0fe                   add      eax, -2
00489FAB  8b3564e88900             mov      esi, dword ptr [0x89e864]
00489FB1  0faf0570e88900           imul     eax, dword ptr [0x89e870]
00489FB8  03c6                     add      eax, esi
00489FBA  3bc8                     cmp      ecx, eax
00489FBC  0f8ee3000000             jle      0x48a0a5
00489FC2  8b4d0c                   mov      ecx, dword ptr [ebp + 0xc]
00489FC5  8a8144010000             mov      al, byte ptr [ecx + 0x144]
00489FCB  84c0                     test     al, al
00489FCD  0f84d2000000             je       0x48a0a5
00489FD3  e9ef1e7a00               jmp      0xc2bec7
00489FD8  3b88f00f0000             cmp      ecx, dword ptr [eax + 0xff0]
00489FDE  7424                     je       0x48a004
00489FE0  8b8040170000             mov      eax, dword ptr [eax + 0x1740]
00489FE6  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
00489FEC  50                       push     eax
00489FED  6a01                     push     1
00489FEF  8d8a18020000             lea      ecx, [edx + 0x218]
00489FF5  e8e6271d00               call     0x65c7e0
00489FFA  3b442424                 cmp      eax, dword ptr [esp + 0x24]
00489FFE  0f8d95000000             jge      0x48a099
0048A004  8d442418                 lea      eax, [esp + 0x18]
0048A008  b9e8f78700               mov      ecx, 0x87f7e8
0048A00D  50                       push     eax
0048A00E  e86dd10f00               call     0x587180
0048A013  84c0                     test     al, al
0048A015  be03000000               mov      esi, 3
0048A01A  7526                     jne      0x48a042
0048A01C  8a4c240f                 mov      cl, byte ptr [esp + 0xf]
0048A020  84c9                     test     cl, cl
0048A022  741a                     je       0x48a03e
0048A024  85f6                     test     esi, esi
0048A026  7e16                     jle      0x48a03e
0048A028  8d4c2418                 lea      ecx, [esp + 0x18]
0048A02C  51                       push     ecx
0048A02D  b9e8f78700               mov      ecx, 0x87f7e8
0048A032  e849d10f00               call     0x587180
0048A037  4e                       dec      esi
0048A038  84c0                     test     al, al
0048A03A  74e0                     je       0x48a01c
0048A03C  eb04                     jmp      0x48a042
0048A03E  84c0                     test     al, al
0048A040  7407                     je       0x48a049
0048A042  8bcf                     mov      ecx, edi
0048A044  e857342800               call     0x70d4a0
0048A049  8b442428                 mov      eax, dword ptr [esp + 0x28]
0048A04D  8b0d24738800             mov      ecx, dword ptr [0x887324]
0048A053  8d942488000000           lea      edx, [esp + 0x88]
0048A05A  52                       push     edx
0048A05B  50                       push     eax
0048A05C  e8df802400               call     0x6d2140
0048A061  8b8c2488000000           mov      ecx, dword ptr [esp + 0x88]
0048A068  8b94248c000000           mov      edx, dword ptr [esp + 0x8c]
0048A06F  6a00                     push     0
0048A071  83ec10                   sub      esp, 0x10
0048A074  8d4180                   lea      eax, [ecx - 0x80]
0048A077  8bdc                     mov      ebx, esp
0048A079  8d4a80                   lea      ecx, [edx - 0x80]
0048A07C  ba00010000               mov      edx, 0x100
0048A081  8903                     mov      dword ptr [ebx], eax
0048A083  8bf2                     mov      esi, edx
0048A085  894b04                   mov      dword ptr [ebx + 4], ecx
0048A088  8b0d24738800             mov      ecx, dword ptr [0x887324]
0048A08E  895308                   mov      dword ptr [ebx + 8], edx
0048A091  89730c                   mov      dword ptr [ebx + 0xc], esi
0048A094  e8f7862400               call     0x6d2790
0048A099  8b1d30adab00             mov      ebx, dword ptr [0xabad30]
0048A09F  8b152810aa00             mov      edx, dword ptr [0xaa1028]
0048A0A5  8b4738                   mov      eax, dword ptr [edi + 0x38]
0048A0A8  8b351cadab00             mov      esi, dword ptr [0xabad1c]
0048A0AE  8b4c2410                 mov      ecx, dword ptr [esp + 0x10]
0048A0B2  2bc6                     sub      eax, esi
0048A0B4  40                       inc      eax
0048A0B5  85c9                     test     ecx, ecx
0048A0B7  7413                     je       0x48a0cc
0048A0B9  8b4944                   mov      ecx, dword ptr [ecx + 0x44]
0048A0BC  81f9ed000000             cmp      ecx, 0xed
0048A0C2  743e                     je       0x48a102
0048A0C4  81f9ee000000             cmp      ecx, 0xee
0048A0CA  7436                     je       0x48a102
0048A0CC  3bc3                     cmp      eax, ebx
0048A0CE  7432                     je       0x48a102
0048A0D0  8d4b01                   lea      ecx, [ebx + 1]
0048A0D3  3bc1                     cmp      eax, ecx
0048A0D5  742b                     je       0x48a102
0048A0D7  8d4b02                   lea      ecx, [ebx + 2]
0048A0DA  3bc1                     cmp      eax, ecx
0048A0DC  7424                     je       0x48a102
0048A0DE  83c303                   add      ebx, 3
0048A0E1  3bc3                     cmp      eax, ebx
0048A0E3  741d                     je       0x48a102
0048A0E5  3bc2                     cmp      eax, edx
0048A0E7  7419                     je       0x48a102
0048A0E9  8d4a01                   lea      ecx, [edx + 1]
0048A0EC  3bc1                     cmp      eax, ecx
0048A0EE  7412                     je       0x48a102
0048A0F0  8d4a02                   lea      ecx, [edx + 2]
0048A0F3  3bc1                     cmp      eax, ecx
0048A0F5  740b                     je       0x48a102
0048A0F7  83c203                   add      edx, 3
0048A0FA  3bc2                     cmp      eax, edx
0048A0FC  0f8512010000             jne      0x48a214
0048A102  8b8740010000             mov      eax, dword ptr [edi + 0x140]
0048A108  f6c401                   test     ah, 1
0048A10B  743a                     je       0x48a147
0048A10D  0fbe871b010000           movsx    eax, byte ptr [edi + 0x11b]
0048A114  8b3570e88900             mov      esi, dword ptr [0x89e870]
0048A11A  8b542428                 mov      edx, dword ptr [esp + 0x28]
0048A11E  8d5801                   lea      ebx, [eax + 1]
0048A121  8b4a08                   mov      ecx, dword ptr [edx + 8]
0048A124  0fafde                   imul     ebx, esi
0048A127  8b1564e88900             mov      edx, dword ptr [0x89e864]
0048A12D  03da                     add      ebx, edx
0048A12F  3bcb                     cmp      ecx, ebx
0048A131  0f8fdd000000             jg       0x48a214
0048A137  83c0fe                   add      eax, -2
0048A13A  0fafc6                   imul     eax, esi
0048A13D  03c2                     add      eax, edx
0048A13F  3bc8                     cmp      ecx, eax
0048A141  0f8ecd000000             jle      0x48a214
0048A147  8b4d0c                   mov      ecx, dword ptr [ebp + 0xc]
0048A14A  8a8144010000             mov      al, byte ptr [ecx + 0x144]
0048A150  84c0                     test     al, al
0048A152  0f84bc000000             je       0x48a214
0048A158  e9191d7a00               jmp      0xc2be76
0048A15D  3b88f00f0000             cmp      ecx, dword ptr [eax + 0xff0]
0048A163  7423                     je       0x48a188
0048A165  8b8040170000             mov      eax, dword ptr [eax + 0x1740]
0048A16B  50                       push     eax
0048A16C  a130b2a800               mov      eax, dword ptr [0xa8b230]
0048A171  6a01                     push     1
0048A173  8d8818020000             lea      ecx, [eax + 0x218]
0048A179  e862261d00               call     0x65c7e0
0048A17E  3b442424                 cmp      eax, dword ptr [esp + 0x24]
0048A182  0f8d8c000000             jge      0x48a214
0048A188  8d4c2418                 lea      ecx, [esp + 0x18]
0048A18C  51                       push     ecx
0048A18D  b9e8f78700               mov      ecx, 0x87f7e8
0048A192  e8e9cf0f00               call     0x587180
0048A197  84c0                     test     al, al
0048A199  be03000000               mov      esi, 3
0048A19E  7526                     jne      0x48a1c6
0048A1A0  8a4c240f                 mov      cl, byte ptr [esp + 0xf]
0048A1A4  84c9                     test     cl, cl
0048A1A6  741a                     je       0x48a1c2
0048A1A8  85f6                     test     esi, esi
0048A1AA  7e16                     jle      0x48a1c2
0048A1AC  8d542418                 lea      edx, [esp + 0x18]
0048A1B0  b9e8f78700               mov      ecx, 0x87f7e8
0048A1B5  52                       push     edx
0048A1B6  e8c5cf0f00               call     0x587180
0048A1BB  4e                       dec      esi
0048A1BC  84c0                     test     al, al
0048A1BE  74e0                     je       0x48a1a0
0048A1C0  eb04                     jmp      0x48a1c6
0048A1C2  84c0                     test     al, al
0048A1C4  7407                     je       0x48a1cd
0048A1C6  8bcf                     mov      ecx, edi
0048A1C8  e8d3322800               call     0x70d4a0
0048A1CD  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
0048A1D1  8d44242c                 lea      eax, [esp + 0x2c]
0048A1D5  50                       push     eax
0048A1D6  51                       push     ecx
0048A1D7  8b0d24738800             mov      ecx, dword ptr [0x887324]
0048A1DD  e85e7f2400               call     0x6d2140
0048A1E2  8b54242c                 mov      edx, dword ptr [esp + 0x2c]
0048A1E6  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
0048A1EA  6a00                     push     0
0048A1EC  83c1a0                   add      ecx, -0x60
0048A1EF  83ec10                   sub      esp, 0x10
0048A1F2  8d42a0                   lea      eax, [edx - 0x60]
0048A1F5  8bdc                     mov      ebx, esp
0048A1F7  bac0000000               mov      edx, 0xc0
0048A1FC  8bf2                     mov      esi, edx
0048A1FE  8903                     mov      dword ptr [ebx], eax
0048A200  894b04                   mov      dword ptr [ebx + 4], ecx
0048A203  8b0d24738800             mov      ecx, dword ptr [0x887324]
0048A209  895308                   mov      dword ptr [ebx + 8], edx
0048A20C  89730c                   mov      dword ptr [ebx + 0xc], esi
0048A20F  e87c852400               call     0x6d2790
0048A214  8b4744                   mov      eax, dword ptr [edi + 0x44]
0048A217  83f84a                   cmp      eax, 0x4a
0048A21A  7c4e                     jl       0x48a26a
0048A21C  83f863                   cmp      eax, 0x63
0048A21F  7f49                     jg       0x48a26a
0048A221  e96b1c7a00               jmp      0xc2be91
0048A226  8b550c                   mov      edx, dword ptr [ebp + 0xc]
0048A229  3b90f00f0000             cmp      edx, dword ptr [eax + 0xff0]
0048A22F  741f                     je       0x48a250
0048A231  8b8040170000             mov      eax, dword ptr [eax + 0x1740]
0048A237  50                       push     eax
0048A238  a130b2a800               mov      eax, dword ptr [0xa8b230]
0048A23D  6a01                     push     1
0048A23F  8d8818020000             lea      ecx, [eax + 0x218]
0048A245  e896251d00               call     0x65c7e0
0048A24A  3b442424                 cmp      eax, dword ptr [esp + 0x24]
0048A24E  7d1a                     jge      0x48a26a
0048A250  8d4c2418                 lea      ecx, [esp + 0x18]
0048A254  51                       push     ecx
0048A255  b9e8f78700               mov      ecx, 0x87f7e8
0048A25A  e841180f00               call     0x57baa0
0048A25F  84c0                     test     al, al
0048A261  7407                     je       0x48a26a
0048A263  8bcf                     mov      ecx, edi
0048A265  e836322800               call     0x70d4a0
0048A26A  8b4744                   mov      eax, dword ptr [edi + 0x44]
0048A26D  3dcd000000               cmp      eax, 0xcd
0048A272  7c50                     jl       0x48a2c4
0048A274  3de6000000               cmp      eax, 0xe6
0048A279  7f49                     jg       0x48a2c4
0048A27B  e92c1c7a00               jmp      0xc2beac
0048A280  8b550c                   mov      edx, dword ptr [ebp + 0xc]
0048A283  3b90f00f0000             cmp      edx, dword ptr [eax + 0xff0]
0048A289  741f                     je       0x48a2aa
0048A28B  8b8040170000             mov      eax, dword ptr [eax + 0x1740]
0048A291  50                       push     eax
0048A292  a130b2a800               mov      eax, dword ptr [0xa8b230]
0048A297  6a01                     push     1
0048A299  8d8818020000             lea      ecx, [eax + 0x218]
0048A29F  e83c251d00               call     0x65c7e0
0048A2A4  3b442424                 cmp      eax, dword ptr [esp + 0x24]
0048A2A8  7d1a                     jge      0x48a2c4
0048A2AA  8d4c2418                 lea      ecx, [esp + 0x18]
0048A2AE  51                       push     ecx
0048A2AF  b9e8f78700               mov      ecx, 0x87f7e8
0048A2B4  e8372a0f00               call     0x57ccf0
0048A2B9  84c0                     test     al, al
0048A2BB  7407                     je       0x48a2c4
0048A2BD  8bcf                     mov      ecx, edi
0048A2BF  e8dc312800               call     0x70d4a0
0048A2C4  8b4744                   mov      eax, dword ptr [edi + 0x44]
0048A2C7  83f8ff                   cmp      eax, -1
0048A2CA  0f8463010000             je       0x48a433
0048A2D0  8b15843da800             mov      edx, dword ptr [0xa83d84]
0048A2D6  8b0482                   mov      eax, dword ptr [edx + eax*4]
0048A2D9  8a88b0020000             mov      cl, byte ptr [eax + 0x2b0]
0048A2DF  84c9                     test     cl, cl
0048A2E1  0f844c010000             je       0x48a433
0048A2E7  8bcf                     mov      ecx, edi
0048A2E9  e882cbffff               call     0x486e70
0048A2EE  8bcf                     mov      ecx, edi
0048A2F0  c74744ffffffff           mov      dword ptr [edi + 0x44], 0xffffffff
0048A2F7  6aff                     push     -1
0048A2F9  e8b22fffff               call     0x47d2b0
0048A2FE  8d7724                   lea      esi, [edi + 0x24]
0048A301  b9e8f78700               mov      ecx, 0x87f7e8
0048A306  56                       push     esi
0048A307  e854310e00               call     0x56d460
0048A30C  b9e8f78700               mov      ecx, 0x87f7e8
0048A311  56                       push     esi
0048A312  e839a20f00               call     0x584550
0048A317  8bcf                     mov      ecx, edi
0048A319  e882312800               call     0x70d4a0
0048A31E  68c8010000               push     0x1c8
0048A323  e8efea3300               call     0x7c8e17
0048A328  83c404                   add      esp, 4
0048A32B  85c0                     test     eax, eax
0048A32D  7425                     je       0x48a354
0048A32F  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
0048A335  8b742428                 mov      esi, dword ptr [esp + 0x28]
0048A339  6a00                     push     0
0048A33B  6a00                     push     0
0048A33D  8b5154                   mov      edx, dword ptr [ecx + 0x54]
0048A340  6800060000               push     0x600
0048A345  6a01                     push     1
0048A347  6a00                     push     0
0048A349  56                       push     esi
0048A34A  52                       push     edx
0048A34B  8bc8                     mov      ecx, eax
0048A34D  e84e7bf9ff               call     0x421ea0
0048A352  eb04                     jmp      0x48a358
0048A354  8b742428                 mov      esi, dword ptr [esp + 0x28]
0048A358  8b4514                   mov      eax, dword ptr [ebp + 0x14]
0048A35B  50                       push     eax
0048A35C  a1e0718800               mov      eax, dword ptr [0x8871e0]
0048A361  6a01                     push     1
0048A363  8b88a80f0000             mov      ecx, dword ptr [eax + 0xfa8]
0048A369  8b500c                   mov      edx, dword ptr [eax + 0xc]
0048A36C  51                       push     ecx
0048A36D  6a00                     push     0
0048A36F  8bce                     mov      ecx, esi
0048A371  e80aefffff               call     0x489280
0048A376  8b15e0718800             mov      edx, dword ptr [0x8871e0]
0048A37C  33ff                     xor      edi, edi
0048A37E  8b4268                   mov      eax, dword ptr [edx + 0x68]
0048A381  85c0                     test     eax, eax
0048A383  7e4f                     jle      0x48a3d4
0048A385  a130b2a800               mov      eax, dword ptr [0xa8b230]
0048A38A  6a63                     push     0x63
0048A38C  6a00                     push     0
0048A38E  8d8818020000             lea      ecx, [eax + 0x218]
0048A394  e847241d00               call     0x65c7e0
0048A399  83f80f                   cmp      eax, 0xf
0048A39C  7c0e                     jl       0x48a3ac
0048A39E  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
0048A3A4  47                       inc      edi
0048A3A5  3b7968                   cmp      edi, dword ptr [ecx + 0x68]
0048A3A8  7cdb                     jl       0x48a385
0048A3AA  eb28                     jmp      0x48a3d4
0048A3AC  6848010000               push     0x148
0048A3B1  e861ea3300               call     0x7c8e17
0048A3B6  83c404                   add      esp, 4
0048A3B9  85c0                     test     eax, eax
0048A3BB  7417                     je       0x48a3d4
0048A3BD  8b15e0718800             mov      edx, dword ptr [0x8871e0]
0048A3C3  6a00                     push     0
0048A3C5  56                       push     esi
0048A3C6  8b4a5c                   mov      ecx, dword ptr [edx + 0x5c]
0048A3C9  8b14b9                   mov      edx, dword ptr [ecx + edi*4]
0048A3CC  8bc8                     mov      ecx, eax
0048A3CE  52                       push     edx
0048A3CF  e8dcef2b00               call     0x7493b0
0048A3D4  a130b2a800               mov      eax, dword ptr [0xa8b230]
0048A3D9  6a63                     push     0x63
0048A3DB  6a00                     push     0
0048A3DD  8d8818020000             lea      ecx, [eax + 0x218]
0048A3E3  e8f8231d00               call     0x65c7e0
0048A3E8  83f819                   cmp      eax, 0x19
0048A3EB  7d4a                     jge      0x48a437
0048A3ED  6800010000               push     0x100
0048A3F2  e820ea3300               call     0x7c8e17
0048A3F7  83c404                   add      esp, 4
0048A3FA  85c0                     test     eax, eax
0048A3FC  7428                     je       0x48a426
0048A3FE  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
0048A404  6a00                     push     0
0048A406  6830e88900               push     0x89e830
0048A40B  6a00                     push     0
0048A40D  8b5174                   mov      edx, dword ptr [ecx + 0x74]
0048A410  6a00                     push     0
0048A412  56                       push     esi
0048A413  52                       push     edx
0048A414  8bc8                     mov      ecx, eax
0048A416  e835381a00               call     0x62dc50
0048A41B  8bc8                     mov      ecx, eax
0048A41D  56                       push     esi
0048A41E  56                       push     esi
0048A41F  e85c3f1a00               call     0x62e380
0048A424  eb11                     jmp      0x48a437
0048A426  33c0                     xor      eax, eax
0048A428  56                       push     esi
0048A429  56                       push     esi
0048A42A  8bc8                     mov      ecx, eax
0048A42C  e84f3f1a00               call     0x62e380
0048A431  eb04                     jmp      0x48a437
0048A433  8b742428                 mov      esi, dword ptr [esp + 0x28]
0048A437  e922dd7900               jmp      0xc2815e
0048A43C  90                       nop      
0048A43D  90                       nop      
0048A43E  90                       nop      
0048A43F  90                       nop      
0048A440  85c0                     test     eax, eax
0048A442  743a                     je       0x48a47e
0048A444  6800010000               push     0x100
0048A449  e8c9e93300               call     0x7c8e17
0048A44E  83c404                   add      esp, 4
0048A451  85c0                     test     eax, eax
0048A453  741e                     je       0x48a473
0048A455  8b4d14                   mov      ecx, dword ptr [ebp + 0x14]
0048A458  8b9740010000             mov      edx, dword ptr [edi + 0x140]
0048A45E  51                       push     ecx
0048A45F  6830e88900               push     0x89e830
0048A464  6a00                     push     0
0048A466  6a00                     push     0
0048A468  56                       push     esi
0048A469  52                       push     edx
0048A46A  8bc8                     mov      ecx, eax
0048A46C  e8df371a00               call     0x62dc50
0048A471  eb02                     jmp      0x48a475
0048A473  33c0                     xor      eax, eax
0048A475  56                       push     esi
0048A476  56                       push     esi
0048A477  8bc8                     mov      ecx, eax
0048A479  e8023f1a00               call     0x62e380
0048A47E  8a54241f                 mov      dl, byte ptr [esp + 0x1f]
0048A482  33c0                     xor      eax, eax
0048A484  84d2                     test     dl, dl
0048A486  0f94c0                   sete     al
0048A489  8bf0                     mov      esi, eax
0048A48B  8b44243c                 mov      eax, dword ptr [esp + 0x3c]
0048A48F  85c0                     test     eax, eax
0048A491  c744243844517e00         mov      dword ptr [esp + 0x38], 0x7e5144
0048A499  7411                     je       0x48a4ac
0048A49B  8a4c2445                 mov      cl, byte ptr [esp + 0x45]
0048A49F  84c9                     test     cl, cl
0048A4A1  7409                     je       0x48a4ac
0048A4A3  50                       push     eax
0048A4A4  e894e63300               call     0x7c8b3d
0048A4A9  83c404                   add      esp, 4
0048A4AC  8bc6                     mov      eax, esi
0048A4AE  5f                       pop      edi
0048A4AF  5e                       pop      esi
0048A4B0  5b                       pop      ebx
0048A4B1  8be5                     mov      esp, ebp
0048A4B3  5d                       pop      ebp
0048A4B4  c21000                   ret      0x10
0048A4B7  8b44243c                 mov      eax, dword ptr [esp + 0x3c]
0048A4BB  c744243844517e00         mov      dword ptr [esp + 0x38], 0x7e5144
0048A4C3  3bc3                     cmp      eax, ebx
0048A4C5  7411                     je       0x48a4d8
0048A4C7  8a4c2445                 mov      cl, byte ptr [esp + 0x45]
0048A4CB  84c9                     test     cl, cl
0048A4CD  7409                     je       0x48a4d8
0048A4CF  50                       push     eax
0048A4D0  e868e63300               call     0x7c8b3d
0048A4D5  83c404                   add      esp, 4
0048A4D8  5f                       pop      edi
0048A4D9  5e                       pop      esi
0048A4DA  b801000000               mov      eax, 1
0048A4DF  5b                       pop      ebx
0048A4E0  8be5                     mov      esp, ebp
0048A4E2  5d                       pop      ebp
0048A4E3  c21000                   ret      0x10
0048A4E6  90                       nop      
0048A4E7  90                       nop      
0048A4E8  90                       nop      
0048A4E9  90                       nop      
0048A4EA  90                       nop      
0048A4EB  90                       nop      
0048A4EC  90                       nop      
0048A4ED  90                       nop      
0048A4EE  90                       nop      
0048A4EF  90                       nop      
0048A4F0  53                       push     ebx
0048A4F1  56                       push     esi
0048A4F2  57                       push     edi
0048A4F3  8bf9                     mov      edi, ecx
0048A4F5  85ff                     test     edi, edi
0048A4F7  8bf2                     mov      esi, edx
0048A4F9  0f8419010000             je       0x48a618
0048A4FF  85f6                     test     esi, esi
0048A501  0f8411010000             je       0x48a618
0048A507  837c241002               cmp      dword ptr [esp + 0x10], 2
0048A50C  0f8588000000             jne      0x48a59a
0048A512  8a864d010000             mov      al, byte ptr [esi + 0x14d]
0048A518  84c0                     test     al, al
0048A51A  747e                     je       0x48a59a
0048A51C  8b5c2414                 mov      ebx, dword ptr [esp + 0x14]
0048A520  b9e8f78700               mov      ecx, 0x87f7e8
0048A525  53                       push     ebx
0048A526  e805b20d00               call     0x565730
0048A52B  8b8840010000             mov      ecx, dword ptr [eax + 0x140]
0048A531  f6c501                   test     ch, 1
0048A534  7564                     jne      0x48a59a
0048A536  53                       push     ebx
0048A537  b9e8f78700               mov      ecx, 0x87f7e8
0048A53C  e83fdb0e00               call     0x578080
0048A541  8b0d70e88900             mov      ecx, dword ptr [0x89e870]
0048A547  8d1448                   lea      edx, [eax + ecx*2]
0048A54A  8b4308                   mov      eax, dword ptr [ebx + 8]
0048A54D  3bc2                     cmp      eax, edx
0048A54F  7d49                     jge      0x48a59a
0048A551  8b35e0718800             mov      esi, dword ptr [0x8871e0]
0048A557  8b8ed00b0000             mov      ecx, dword ptr [esi + 0xbd0]
0048A55D  85c9                     test     ecx, ecx
0048A55F  0f84b3000000             je       0x48a618
0048A565  8d04cd00000000           lea      eax, [ecx*8]
0048A56C  2bc1                     sub      eax, ecx
0048A56E  8d4c80ff                 lea      ecx, [eax + eax*4 - 1]
0048A572  3bf9                     cmp      edi, ecx
0048A574  7d02                     jge      0x48a578
0048A576  8bcf                     mov      ecx, edi
0048A578  b8eba00eea               mov      eax, 0xea0ea0eb
0048A57D  5f                       pop      edi
0048A57E  f7e9                     imul     ecx
0048A580  03d1                     add      edx, ecx
0048A582  8b8ec40b0000             mov      ecx, dword ptr [esi + 0xbc4]
0048A588  c1fa05                   sar      edx, 5
0048A58B  8bc2                     mov      eax, edx
0048A58D  5e                       pop      esi
0048A58E  c1e81f                   shr      eax, 0x1f
0048A591  03d0                     add      edx, eax
0048A593  5b                       pop      ebx
0048A594  8b0491                   mov      eax, dword ptr [ecx + edx*4]
0048A597  c20800                   ret      8
0048A59A  e9ede47900               jmp      0xc28a8c
0048A59F  90                       nop      
0048A5A0  90                       nop      
0048A5A1  90                       nop      
0048A5A2  90                       nop      
0048A5A3  90                       nop      
0048A5A4  90                       nop      
0048A5A5  90                       nop      
0048A5A6  90                       nop      
0048A5A7  90                       nop      
0048A5A8  90                       nop      
0048A5A9  90                       nop      
0048A5AA  90                       nop      
0048A5AB  90                       nop      
0048A5AC  90                       nop      
0048A5AD  90                       nop      
0048A5AE  90                       nop      
0048A5AF  90                       nop      
0048A5B0  90                       nop      
0048A5B1  90                       nop      
0048A5B2  90                       nop      
0048A5B3  8b8614010000             mov      eax, dword ptr [esi + 0x114]
0048A5B9  85c0                     test     eax, eax
0048A5BB  745b                     je       0x48a618
0048A5BD  8a8e01020000             mov      cl, byte ptr [esi + 0x201]
0048A5C3  84c9                     test     cl, cl
0048A5C5  7424                     je       0x48a5eb
0048A5C7  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0048A5CD  48                       dec      eax
0048A5CE  50                       push     eax
0048A5CF  6a00                     push     0
0048A5D1  8d8a18020000             lea      ecx, [edx + 0x218]
0048A5D7  e804221d00               call     0x65c7e0
0048A5DC  8b8e08010000             mov      ecx, dword ptr [esi + 0x108]
0048A5E2  5f                       pop      edi
0048A5E3  5e                       pop      esi
0048A5E4  8b0481                   mov      eax, dword ptr [ecx + eax*4]
0048A5E7  5b                       pop      ebx
0048A5E8  c20800                   ret      8
0048A5EB  8d0480                   lea      eax, [eax + eax*4]
0048A5EE  8d4480ff                 lea      eax, [eax + eax*4 - 1]
0048A5F2  3bf8                     cmp      edi, eax
0048A5F4  7c02                     jl       0x48a5f8
0048A5F6  8bf8                     mov      edi, eax
0048A5F8  b81f85eb51               mov      eax, 0x51eb851f
0048A5FD  8b8e08010000             mov      ecx, dword ptr [esi + 0x108]
0048A603  f7ef                     imul     edi
0048A605  c1fa03                   sar      edx, 3
0048A608  8bc2                     mov      eax, edx
0048A60A  5f                       pop      edi
0048A60B  c1e81f                   shr      eax, 0x1f
0048A60E  03d0                     add      edx, eax
0048A610  5e                       pop      esi
0048A611  5b                       pop      ebx
0048A612  8b0491                   mov      eax, dword ptr [ecx + edx*4]
0048A615  c20800                   ret      8
0048A618  5f                       pop      edi
0048A619  5e                       pop      esi
0048A61A  33c0                     xor      eax, eax
0048A61C  5b                       pop      ebx
0048A61D  c20800                   ret      8
