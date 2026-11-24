004834A0 8b442404                 mov      eax, dword ptr [esp + 4]
004834A4 53                       push     ebx
004834A5 55                       push     ebp
004834A6 56                       push     esi
004834A7 83f804                   cmp      eax, 4
004834AA 57                       push     edi
004834AB 8bf1                     mov      esi, ecx
004834AD 0f844c010000             je       0x4835ff
004834B3 8b7c2420                 mov      edi, dword ptr [esp + 0x20]
004834B7 8b6c2424                 mov      ebp, dword ptr [esp + 0x24]
004834BB 8b5c242c                 mov      ebx, dword ptr [esp + 0x2c]
004834BF 83ffff                   cmp      edi, -1
004834C2 741d                     je       0x4834e1
004834C4 53                       push     ebx
004834C5 8d4624                   lea      eax, [esi + 0x24]
004834C8 55                       push     ebp
004834C9 50                       push     eax
004834CA b9e8f78700               mov      ecx, 0x87f7e8
004834CF e85c9d0e00               call     0x56d230
004834D4 3bf8                     cmp      edi, eax
004834D6 7409                     je       0x4834e1
004834D8 5f                       pop      edi
004834D9 5e                       pop      esi
004834DA 5d                       pop      ebp
004834DB 32c0                     xor      al, al
004834DD 5b                       pop      ebx
004834DE c21c00                   ret      0x1c
004834E1 8b442428                 mov      eax, dword ptr [esp + 0x28]
004834E5 ba00010000               mov      edx, 0x100
004834EA 83f8ff                   cmp      eax, -1
004834ED 7438                     je       0x483527
004834EF 0fbe8e1b010000           movsx    ecx, byte ptr [esi + 0x11b]
004834F6 3bc1                     cmp      eax, ecx
004834F8 7418                     je       0x483512
004834FA 859640010000             test     dword ptr [esi + 0x140], edx
00483500 7407                     je       0x483509
00483502 83c104                   add      ecx, 4
00483505 3bc1                     cmp      eax, ecx
00483507 741e                     je       0x483527
00483509 5f                       pop      edi
0048350A 5e                       pop      esi
0048350B 5d                       pop      ebp
0048350C 32c0                     xor      al, al
0048350E 5b                       pop      ebx
0048350F c21c00                   ret      0x1c
00483512 859640010000             test     dword ptr [esi + 0x140], edx
00483518 740d                     je       0x483527
0048351A 84db                     test     bl, bl
0048351C 7509                     jne      0x483527
0048351E 5f                       pop      edi
0048351F 5e                       pop      esi
00483520 5d                       pop      ebp
00483521 32c0                     xor      al, al
00483523 5b                       pop      ebx
00483524 c21c00                   ret      0x1c
00483527 32c9                     xor      cl, cl
00483529 83f8ff                   cmp      eax, -1
0048352C 740e                     je       0x48353c
0048352E 0fbebe1b010000           movsx    edi, byte ptr [esi + 0x11b]
00483535 83c704                   add      edi, 4
00483538 3bc7                     cmp      eax, edi
0048353A 7514                     jne      0x483550
0048353C 859640010000             test     dword ptr [esi + 0x140], edx
00483542 740c                     je       0x483550
00483544 33c0                     xor      eax, eax
00483546 b101                     mov      cl, 1
00483548 8a8628010000             mov      al, byte ptr [esi + 0x128]
0048354E eb08                     jmp      0x483558
00483550 33c0                     xor      eax, eax
00483552 8a8624010000             mov      al, byte ptr [esi + 0x124]
00483558 8a542418                 mov      dl, byte ptr [esp + 0x18]
0048355C 84d2                     test     dl, dl
0048355E 7405                     je       0x483565
00483560 25e0000000               and      eax, 0xe0
00483565 8a54241c                 mov      dl, byte ptr [esp + 0x1c]
00483569 84d2                     test     dl, dl
0048356B 7403                     je       0x483570
0048356D 83e05f                   and      eax, 0x5f
00483570 85c0                     test     eax, eax
00483572 7409                     je       0x48357d
00483574 5f                       pop      edi
00483575 5e                       pop      esi
00483576 5d                       pop      ebp
00483577 32c0                     xor      al, al
00483579 5b                       pop      ebx
0048357A c21c00                   ret      0x1c
0048357D 8b86ec000000             mov      eax, dword ptr [esi + 0xec]
00483583 8b7644                   mov      esi, dword ptr [esi + 0x44]
00483586 83feff                   cmp      esi, -1
00483589 744a                     je       0x4835d5
0048358B 8b15843da800             mov      edx, dword ptr [0xa83d84]
00483591 8b34b2                   mov      esi, dword ptr [edx + esi*4]
00483594 85f6                     test     esi, esi
00483596 743d                     je       0x4835d5
00483598 8a96a8020000             mov      dl, byte ptr [esi + 0x2a8]
0048359E 84d2                     test     dl, dl
004835A0 7433                     je       0x4835d5
004835A2 83fd02                   cmp      ebp, 2
004835A5 742c                     je       0x4835d3
004835A7 83fd03                   cmp      ebp, 3
004835AA 7427                     je       0x4835d3
004835AC 83fd08                   cmp      ebp, 8
004835AF 7422                     je       0x4835d3
004835B1 83fd01                   cmp      ebp, 1
004835B4 7405                     je       0x4835bb
004835B6 83fd04                   cmp      ebp, 4
004835B9 750a                     jne      0x4835c5
004835BB 8a862d020000             mov      al, byte ptr [esi + 0x22d]
004835C1 84c0                     test     al, al
004835C3 750e                     jne      0x4835d3
004835C5 83fd0c                   cmp      ebp, 0xc
004835C8 7409                     je       0x4835d3
004835CA 5f                       pop      edi
004835CB 5e                       pop      esi
004835CC 5d                       pop      ebp
004835CD 32c0                     xor      al, al
004835CF 5b                       pop      ebx
004835D0 c21c00                   ret      0x1c
004835D3 33c0                     xor      eax, eax
004835D5 8b542414                 mov      edx, dword ptr [esp + 0x14]
004835D9 8d14c2                   lea      edx, [edx + eax*8]
004835DC 03c2                     add      eax, edx
004835DE d9048540ea8900           fld      dword ptr [eax*4 + 0x89ea40]
004835E5 d81d48177e00             fcomp    dword ptr [0x7e1748]
004835EB dfe0                     fnstsw   ax
004835ED f6c440                   test     ah, 0x40
004835F0 740d                     je       0x4835ff
004835F2 84c9                     test     cl, cl
004835F4 7509                     jne      0x4835ff
004835F6 5f                       pop      edi
004835F7 5e                       pop      esi
004835F8 5d                       pop      ebp
004835F9 32c0                     xor      al, al
004835FB 5b                       pop      ebx
004835FC c21c00                   ret      0x1c
004835FF 5f                       pop      edi
00483600 5e                       pop      esi
00483601 5d                       pop      ebp
00483602 b001                     mov      al, 1
00483604 5b                       pop      ebx
00483605 c21c00                   ret      0x1c
00483608 90                       nop      
00483609 90                       nop      
0048360A 90                       nop      
0048360B 90                       nop      
0048360C 90                       nop      
0048360D 90                       nop      
0048360E 90                       nop      
0048360F 90                       nop      
00483610 8b8140010000             mov      eax, dword ptr [ecx + 0x140]
00483616 c1e808                   shr      eax, 8
00483619 83e001                   and      eax, 1
0048361C c3                       ret      
0048361D 90                       nop      
0048361E 90                       nop      
0048361F 90                       nop      
00483620 a130b2a800               mov      eax, dword ptr [0xa8b230]
00483625 56                       push     esi
00483626 8bf1                     mov      esi, ecx
00483628 8a88a6340000             mov      cl, byte ptr [eax + 0x34a6]
0048362E 84c9                     test     cl, cl
00483630 7504                     jne      0x483636
00483632 32c0                     xor      al, al
00483634 5e                       pop      esi
00483635 c3                       ret      
00483636 8b4e44                   mov      ecx, dword ptr [esi + 0x44]
00483639 e8e2a61700               call     0x5fdd20
0048363E 83f8ff                   cmp      eax, -1
00483641 7504                     jne      0x483647
00483643 32c0                     xor      al, al
00483645 5e                       pop      esi
00483646 c3                       ret      
00483647 8b0decf4b000             mov      ecx, dword ptr [0xb0f4ec]
0048364D 8b0481                   mov      eax, dword ptr [ecx + eax*4]
00483650 8a8e1c010000             mov      cl, byte ptr [esi + 0x11c]
00483656 84c9                     test     cl, cl
00483658 7404                     je       0x48365e
0048365A 32c0                     xor      al, al
0048365C 5e                       pop      esi
0048365D c3                       ret      
0048365E 8b88e4000000             mov      ecx, dword ptr [eax + 0xe4]
00483664 33d2                     xor      edx, edx
00483666 8a961e010000             mov      dl, byte ptr [esi + 0x11e]
0048366C 49                       dec      ecx
0048366D 3bd1                     cmp      edx, ecx
0048366F 7c04                     jl       0x483675
00483671 32c0                     xor      al, al
00483673 5e                       pop      esi
00483674 c3                       ret      
00483675 dd80b0000000             fld      qword ptr [eax + 0xb0]
0048367B dc1d10387e00             fcomp    qword ptr [0x7e3810]
00483681 dfe0                     fnstsw   ax
00483683 f6c401                   test     ah, 1
00483686 7404                     je       0x48368c
00483688 32c0                     xor      al, al
0048368A 5e                       pop      esi
0048368B c3                       ret      
0048368C b001                     mov      al, 1
0048368E 5e                       pop      esi
0048368F c3                       ret      
00483690 a130b2a800               mov      eax, dword ptr [0xa8b230]
00483695 56                       push     esi
00483696 8bf1                     mov      esi, ecx
00483698 57                       push     edi
00483699 f60080                   test     byte ptr [eax], 0x80
0048369C 7505                     jne      0x4836a3
0048369E 5f                       pop      edi
0048369F 32c0                     xor      al, al
004836A1 5e                       pop      esi
004836A2 c3                       ret      
004836A3 8b4e44                   mov      ecx, dword ptr [esi + 0x44]
004836A6 e875a61700               call     0x5fdd20
004836AB 8bf8                     mov      edi, eax
004836AD 83ffff                   cmp      edi, -1
004836B0 7505                     jne      0x4836b7
004836B2 5f                       pop      edi
004836B3 32c0                     xor      al, al
004836B5 5e                       pop      esi
004836B6 c3                       ret      
004836B7 8bc7                     mov      eax, edi
004836B9 33c9                     xor      ecx, ecx
004836BB 8a8e1e010000             mov      cl, byte ptr [esi + 0x11e]
004836C1 99                       cdq      
004836C2 2bc2                     sub      eax, edx
004836C4 d1f8                     sar      eax, 1
004836C6 3bc8                     cmp      ecx, eax
004836C8 7f05                     jg       0x4836cf
004836CA 5f                       pop      edi
004836CB 32c0                     xor      al, al
004836CD 5e                       pop      esi
004836CE c3                       ret      
004836CF 8a861c010000             mov      al, byte ptr [esi + 0x11c]
004836D5 84c0                     test     al, al
004836D7 7405                     je       0x4836de
004836D9 5f                       pop      edi
004836DA 32c0                     xor      al, al
004836DC 5e                       pop      esi
004836DD c3                       ret      
004836DE 8b15ecf4b000             mov      edx, dword ptr [0xb0f4ec]
004836E4 8b04ba                   mov      eax, dword ptr [edx + edi*4]
004836E7 dd80a0000000             fld      qword ptr [eax + 0xa0]
004836ED dc1d10387e00             fcomp    qword ptr [0x7e3810]
004836F3 dfe0                     fnstsw   ax
004836F5 f6c401                   test     ah, 1
004836F8 7405                     je       0x4836ff
004836FA 5f                       pop      edi
004836FB 32c0                     xor      al, al
004836FD 5e                       pop      esi
004836FE c3                       ret      
004836FF 8b86e4000000             mov      eax, dword ptr [esi + 0xe4]
00483705 5f                       pop      edi
00483706 85c0                     test     eax, eax
00483708 0f94c0                   sete     al
0048370B 5e                       pop      esi
0048370C c3                       ret      
0048370D 90                       nop      
0048370E 90                       nop      
0048370F 90                       nop      
00483710 a130b2a800               mov      eax, dword ptr [0xa8b230]
00483715 56                       push     esi
00483716 8bf1                     mov      esi, ecx
00483718 8a88a6340000             mov      cl, byte ptr [eax + 0x34a6]
0048371E 84c9                     test     cl, cl
00483720 745a                     je       0x48377c
00483722 8b4e44                   mov      ecx, dword ptr [esi + 0x44]
00483725 e8f6a51700               call     0x5fdd20
0048372A 83f8ff                   cmp      eax, -1
0048372D 744d                     je       0x48377c
0048372F 8b0decf4b000             mov      ecx, dword ptr [0xb0f4ec]
00483735 8b0481                   mov      eax, dword ptr [ecx + eax*4]
00483738 8a8e1c010000             mov      cl, byte ptr [esi + 0x11c]
0048373E 84c9                     test     cl, cl
00483740 753a                     jne      0x48377c
00483742 8b88e4000000             mov      ecx, dword ptr [eax + 0xe4]
00483748 33d2                     xor      edx, edx
0048374A 8a961e010000             mov      dl, byte ptr [esi + 0x11e]
00483750 49                       dec      ecx
00483751 3bd1                     cmp      edx, ecx
00483753 7d27                     jge      0x48377c
00483755 dd80b0000000             fld      qword ptr [eax + 0xb0]
0048375B dc1d10387e00             fcomp    qword ptr [0x7e3810]
00483761 dfe0                     fnstsw   ax
00483763 f6c401                   test     ah, 1
00483766 7514                     jne      0x48377c
00483768 8b4e44                   mov      ecx, dword ptr [esi + 0x44]
0048376B e8b0a51700               call     0x5fdd20
00483770 6a01                     push     1
00483772 50                       push     eax
00483773 8bce                     mov      ecx, esi
00483775 e8163a0000               call     0x487190
0048377A 5e                       pop      esi
0048377B c3                       ret      
0048377C 32c0                     xor      al, al
0048377E 5e                       pop      esi
0048377F c3                       ret      
00483780 83ec0c                   sub      esp, 0xc
00483783 53                       push     ebx
00483784 8a5c2414                 mov      bl, byte ptr [esp + 0x14]
00483788 55                       push     ebp
00483789 56                       push     esi
0048378A 57                       push     edi
0048378B 8bf9                     mov      edi, ecx
0048378D 84db                     test     bl, bl
0048378F 755a                     jne      0x4837eb
00483791 a130b2a800               mov      eax, dword ptr [0xa8b230]
00483796 f60080                   test     byte ptr [eax], 0x80
00483799 7465                     je       0x483800
0048379B 8b4f44                   mov      ecx, dword ptr [edi + 0x44]
0048379E e87da51700               call     0x5fdd20
004837A3 8bf0                     mov      esi, eax
004837A5 83feff                   cmp      esi, -1
004837A8 7456                     je       0x483800
004837AA 99                       cdq      
004837AB 33c9                     xor      ecx, ecx
004837AD 2bc2                     sub      eax, edx
004837AF 8a8f1e010000             mov      cl, byte ptr [edi + 0x11e]
004837B5 d1f8                     sar      eax, 1
004837B7 3bc8                     cmp      ecx, eax
004837B9 7e45                     jle      0x483800
004837BB 8a871c010000             mov      al, byte ptr [edi + 0x11c]
004837C1 84c0                     test     al, al
004837C3 753b                     jne      0x483800
004837C5 8b15ecf4b000             mov      edx, dword ptr [0xb0f4ec]
004837CB 8b04b2                   mov      eax, dword ptr [edx + esi*4]
004837CE dd80a0000000             fld      qword ptr [eax + 0xa0]
004837D4 dc1d10387e00             fcomp    qword ptr [0x7e3810]
004837DA dfe0                     fnstsw   ax
004837DC f6c401                   test     ah, 1
004837DF 751f                     jne      0x483800
004837E1 8b87e4000000             mov      eax, dword ptr [edi + 0xe4]
004837E7 85c0                     test     eax, eax
004837E9 7515                     jne      0x483800
004837EB 8b4f44                   mov      ecx, dword ptr [edi + 0x44]
004837EE e82da51700               call     0x5fdd20
004837F3 84db                     test     bl, bl
004837F5 89442420                 mov      dword ptr [esp + 0x20], eax
004837F9 7511                     jne      0x48380c
004837FB 83f8ff                   cmp      eax, -1
004837FE 751d                     jne      0x48381d
00483800 5f                       pop      edi
00483801 5e                       pop      esi
00483802 5d                       pop      ebp
00483803 32c0                     xor      al, al
00483805 5b                       pop      ebx
00483806 83c40c                   add      esp, 0xc
00483809 c20400                   ret      4
0048380C 83f8ff                   cmp      eax, -1
0048380F 750c                     jne      0x48381d
00483811 c744242000000000         mov      dword ptr [esp + 0x20], 0
00483819 8b442420                 mov      eax, dword ptr [esp + 0x20]
0048381D 8b0decf4b000             mov      ecx, dword ptr [0xb0f4ec]
00483823 6a07                     push     7
00483825 6a00                     push     0
00483827 8b1481                   mov      edx, dword ptr [ecx + eax*4]
0048382A a130b2a800               mov      eax, dword ptr [0xa8b230]
0048382F 89542420                 mov      dword ptr [esp + 0x20], edx
00483833 8d8818020000             lea      ecx, [eax + 0x218]
00483839 e8a28f1d00               call     0x65c7e0
0048383E 8be8                     mov      ebp, eax
00483840 33db                     xor      ebx, ebx
00483842 8d042b                   lea      eax, [ebx + ebp]
00483845 83e007                   and      eax, 7
00483848 83f808                   cmp      eax, 8
0048384B 7204                     jb       0x483851
0048384D 8bf7                     mov      esi, edi
0048384F eb45                     jmp      0x483896
00483851 8b4f24                   mov      ecx, dword ptr [edi + 0x24]
00483854 83e007                   and      eax, 7
00483857 894c2414                 mov      dword ptr [esp + 0x14], ecx
0048385B 66030c8588f68900         add      cx, word ptr [eax*4 + 0x89f688]
00483863 8d048588f68900           lea      eax, [eax*4 + 0x89f688]
0048386A 66894c2410               mov      word ptr [esp + 0x10], cx
0048386F 668b4802                 mov      cx, word ptr [eax + 2]
00483873 66034c2416               add      cx, word ptr [esp + 0x16]
00483878 8d442414                 lea      eax, [esp + 0x14]
0048387C 50                       push     eax
0048387D 66894c2416               mov      word ptr [esp + 0x16], cx
00483882 8b542414                 mov      edx, dword ptr [esp + 0x14]
00483886 b9e8f78700               mov      ecx, 0x87f7e8
0048388B 89542418                 mov      dword ptr [esp + 0x18], edx
0048388F e80c1f0e00               call     0x5657a0
00483894 8bf0                     mov      esi, eax
00483896 85f6                     test     esi, esi
00483898 7410                     je       0x4838aa
0048389A 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0048389E 51                       push     ecx
0048389F 8bce                     mov      ecx, esi
004838A1 e83a000000               call     0x4838e0
004838A6 84c0                     test     al, al
004838A8 7512                     jne      0x4838bc
004838AA 43                       inc      ebx
004838AB 83fb08                   cmp      ebx, 8
004838AE 7c92                     jl       0x483842
004838B0 5f                       pop      edi
004838B1 5e                       pop      esi
004838B2 5d                       pop      ebp
004838B3 32c0                     xor      al, al
004838B5 5b                       pop      ebx
004838B6 83c40c                   add      esp, 0xc
004838B9 c20400                   ret      4
004838BC 8b542420                 mov      edx, dword ptr [esp + 0x20]
004838C0 6a03                     push     3
004838C2 52                       push     edx
004838C3 8bce                     mov      ecx, esi
004838C5 e8c6380000               call     0x487190
004838CA 5f                       pop      edi
004838CB 5e                       pop      esi
004838CC 5d                       pop      ebp
004838CD 5b                       pop      ebx
004838CE 83c40c                   add      esp, 0xc
004838D1 c20400                   ret      4
004838D4 90                       nop      
004838D5 90                       nop      
004838D6 90                       nop      
004838D7 90                       nop      
004838D8 90                       nop      
004838D9 90                       nop      
004838DA 90                       nop      
004838DB 90                       nop      
004838DC 90                       nop      
004838DD 90                       nop      
004838DE 90                       nop      
004838DF 90                       nop      
004838E0 56                       push     esi
004838E1 57                       push     edi
004838E2 8bf9                     mov      edi, ecx
004838E4 6a01                     push     1
004838E6 b9e8f78700               mov      ecx, 0x87f7e8
004838EB 8d4724                   lea      eax, [edi + 0x24]
004838EE 50                       push     eax
004838EF e86c4b0f00               call     0x578460
004838F4 84c0                     test     al, al
004838F6 0f84ed000000             je       0x4839e9
004838FC 8b8740010000             mov      eax, dword ptr [edi + 0x140]
00483902 f6c405                   test     ah, 5
00483905 0f85de000000             jne      0x4839e9
0048390B a0a0e9a800               mov      al, byte ptr [0xa8e9a0]
00483910 84c0                     test     al, al
00483912 0f8484000000             je       0x48399c
00483918 8bb7e4000000             mov      esi, dword ptr [edi + 0xe4]
0048391E 85f6                     test     esi, esi
00483920 743e                     je       0x483960
00483922 8b16                     mov      edx, dword ptr [esi]
00483924 8bce                     mov      ecx, esi
00483926 ff522c                   call     dword ptr [edx + 0x2c]
00483929 83f806                   cmp      eax, 6
0048392C 7409                     je       0x483937
0048392E 8b7630                   mov      esi, dword ptr [esi + 0x30]
00483931 85f6                     test     esi, esi
00483933 75ed                     jne      0x483922
00483935 eb29                     jmp      0x483960
00483937 85f6                     test     esi, esi
00483939 7425                     je       0x483960
0048393B 8b466c                   mov      eax, dword ptr [esi + 0x6c]
0048393E 85c0                     test     eax, eax
00483940 7e1e                     jle      0x483960
00483942 8bb620050000             mov      esi, dword ptr [esi + 0x520]
00483948 8a869a0c0000             mov      al, byte ptr [esi + 0xc9a]
0048394E 84c0                     test     al, al
00483950 750e                     jne      0x483960
00483952 8a8601170000             mov      al, byte ptr [esi + 0x1701]
00483958 84c0                     test     al, al
0048395A 0f8489000000             je       0x4839e9
00483960 a0a0e9a800               mov      al, byte ptr [0xa8e9a0]
00483965 84c0                     test     al, al
00483967 7433                     je       0x48399c
00483969 8bb7e4000000             mov      esi, dword ptr [edi + 0xe4]
0048396F 85f6                     test     esi, esi
00483971 7429                     je       0x48399c
00483973 8b06                     mov      eax, dword ptr [esi]
00483975 8bce                     mov      ecx, esi
00483977 ff502c                   call     dword ptr [eax + 0x2c]
0048397A 83f824                   cmp      eax, 0x24
0048397D 7409                     je       0x483988
0048397F 8b7630                   mov      esi, dword ptr [esi + 0x30]
00483982 85f6                     test     esi, esi
00483984 75ed                     jne      0x483973
00483986 eb14                     jmp      0x48399c
00483988 85f6                     test     esi, esi
0048398A 7410                     je       0x48399c
0048398C 8b8ec8000000             mov      ecx, dword ptr [esi + 0xc8]
00483992 8a81b1020000             mov      al, byte ptr [ecx + 0x2b1]
00483998 84c0                     test     al, al
0048399A 754d                     jne      0x4839e9
0048399C 8b87ec000000             mov      eax, dword ptr [edi + 0xec]
004839A2 8d14c0                   lea      edx, [eax + eax*8]
004839A5 8a049560ea8900           mov      al, byte ptr [edx*4 + 0x89ea60]
004839AC 84c0                     test     al, al
004839AE 7439                     je       0x4839e9
004839B0 837f44ff                 cmp      dword ptr [edi + 0x44], -1
004839B4 7533                     jne      0x4839e9
004839B6 8a871c010000             mov      al, byte ptr [edi + 0x11c]
004839BC 84c0                     test     al, al
004839BE 7529                     jne      0x4839e9
004839C0 8b4738                   mov      eax, dword ptr [edi + 0x38]
004839C3 85c0                     test     eax, eax
004839C5 7c1b                     jl       0x4839e2
004839C7 3b0538eda800             cmp      eax, dword ptr [0xa8ed38]
004839CD 7d13                     jge      0x4839e2
004839CF 8b0d2ceda800             mov      ecx, dword ptr [0xa8ed2c]
004839D5 8b1481                   mov      edx, dword ptr [ecx + eax*4]
004839D8 8a8206030000             mov      al, byte ptr [edx + 0x306]
004839DE 84c0                     test     al, al
004839E0 7407                     je       0x4839e9
004839E2 5f                       pop      edi
004839E3 b001                     mov      al, 1
004839E5 5e                       pop      esi
004839E6 c20400                   ret      4
004839E9 5f                       pop      edi
004839EA 32c0                     xor      al, al
004839EC 5e                       pop      esi
004839ED c20400                   ret      4
004839F0 51                       push     ecx
004839F1 53                       push     ebx
004839F2 55                       push     ebp
004839F3 8b6c2414                 mov      ebp, dword ptr [esp + 0x14]
004839F7 56                       push     esi
004839F8 8b742414                 mov      esi, dword ptr [esp + 0x14]
004839FC 57                       push     edi
004839FD 55                       push     ebp
004839FE 56                       push     esi
