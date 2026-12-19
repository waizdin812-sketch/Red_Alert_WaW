# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
006F8960  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F8964  53                       push     ebx
006F8965  55                       push     ebp
006F8966  56                       push     esi
006F8967  8bf1                     mov      esi, ecx
006F8969  57                       push     edi
006F896A  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
006F896E  8b7c241c                 mov      edi, dword ptr [esp + 0x1c]
006F8972  c70000000000             mov      dword ptr [eax], 0
006F8978  57                       push     edi
006F8979  c70100000000             mov      dword ptr [ecx], 0
006F897F  b9e8f78700               mov      ecx, 0x87f7e8
006F8984  e817cee6ff               call     0x5657a0
006F8989  8b6c242c                 mov      ebp, dword ptr [esp + 0x2c]
006F898D  8bd8                     mov      ebx, eax
006F898F  83fdff                   cmp      ebp, -1
006F8992  742b                     je       0x6f89bf
006F8994  8b16                     mov      edx, dword ptr [esi]
006F8996  6a01                     push     1
006F8998  8bce                     mov      ecx, esi
006F899A  ff9284000000             call     dword ptr [edx + 0x84]
006F89A0  8b80b4050000             mov      eax, dword ptr [eax + 0x5b4]
006F89A6  b9e8f78700               mov      ecx, 0x87f7e8
006F89AB  50                       push     eax
006F89AC  57                       push     edi
006F89AD  e87e48e7ff               call     0x56d230
006F89B2  3bc5                     cmp      eax, ebp
006F89B4  7409                     je       0x6f89bf
006F89B6  5f                       pop      edi
006F89B7  5e                       pop      esi
006F89B8  5d                       pop      ebp
006F89B9  32c0                     xor      al, al
006F89BB  5b                       pop      ebx
006F89BC  c21c00                   ret      0x1c
006F89BF  8bbbe8000000             mov      edi, dword ptr [ebx + 0xe8]
006F89C5  33ed                     xor      ebp, ebp
006F89C7  85ff                     test     edi, edi
006F89C9  7506                     jne      0x6f89d1
006F89CB  8bbbe4000000             mov      edi, dword ptr [ebx + 0xe4]
006F89D1  8b8e1c010000             mov      ecx, dword ptr [esi + 0x11c]
006F89D7  33db                     xor      ebx, ebx
006F89D9  85c9                     test     ecx, ecx
006F89DB  c644241c00               mov      byte ptr [esp + 0x1c], 0
006F89E0  742d                     je       0x6f8a0f
006F89E2  8b11                     mov      edx, dword ptr [ecx]
006F89E4  ff9284000000             call     dword ptr [edx + 0x84]
006F89EA  8a88e4050000             mov      cl, byte ptr [eax + 0x5e4]
006F89F0  84c9                     test     cl, cl
006F89F2  741b                     je       0x6f8a0f
006F89F4  8bce                     mov      ecx, esi
006F89F6  e9c5445300               jmp      0xc2cec0
006F89FB  90                       nop      
006F89FC  90                       nop      
006F89FD  90                       nop      
006F89FE  90                       nop      
006F89FF  90                       nop      
006F8A00  85c0                     test     eax, eax
006F8A02  740b                     je       0x6f8a0f
006F8A04  8b981c020000             mov      ebx, dword ptr [eax + 0x21c]
006F8A0A  c644241c01               mov      byte ptr [esp + 0x1c], 1
006F8A0F  85ff                     test     edi, edi
006F8A11  0f8436010000             je       0x6f8b4d
006F8A17  3bfe                     cmp      edi, esi
006F8A19  0f841f010000             je       0x6f8b3e
006F8A1F  85ff                     test     edi, edi
006F8A21  7507                     jne      0x6f8a2a
006F8A23  33ed                     xor      ebp, ebp
006F8A25  e914010000               jmp      0x6f8b3e
006F8A2A  f6471401                 test     byte ptr [edi + 0x14], 1
006F8A2E  74f3                     je       0x6f8a23
006F8A30  6aff                     push     -1
006F8A32  8bce                     mov      ecx, esi
006F8A34  8bef                     mov      ebp, edi
006F8A36  e835afffff               call     0x6f3970
006F8A3B  85c0                     test     eax, eax
006F8A3D  7d37                     jge      0x6f8a76
006F8A3F  8bcf                     mov      ecx, edi
006F8A41  e81ad2efff               call     0x5f5c60
006F8A46  8b0de0718800             mov      ecx, dword ptr [0x8871e0]
006F8A4C  dc99f8160000             fcomp    qword ptr [ecx + 0x16f8]
006F8A52  dfe0                     fnstsw   ax
006F8A54  f6c401                   test     ah, 1
006F8A57  0f84e1000000             je       0x6f8b3e
006F8A5D  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8A63  57                       push     edi
006F8A64  e82710e0ff               call     0x4f9a90
006F8A69  84c0                     test     al, al
006F8A6B  0f85d8000000             jne      0x6f8b49
006F8A71  e9c8000000               jmp      0x6f8b3e
006F8A76  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8A7C  57                       push     edi
006F8A7D  e80e10e0ff               call     0x4f9a90
006F8A82  84c0                     test     al, al
006F8A84  750c                     jne      0x6f8a92
006F8A86  8a44241c                 mov      al, byte ptr [esp + 0x1c]
006F8A8A  84c0                     test     al, al
006F8A8C  0f84b7000000             je       0x6f8b49
006F8A92  8b16                     mov      edx, dword ptr [esi]
006F8A94  8bce                     mov      ecx, esi
006F8A96  ff9284000000             call     dword ptr [edx + 0x84]
006F8A9C  8a88c0060000             mov      cl, byte ptr [eax + 0x6c0]
006F8AA2  84c9                     test     cl, cl
006F8AA4  0f859f000000             jne      0x6f8b49
006F8AAA  8a8698020000             mov      al, byte ptr [esi + 0x298]
006F8AB0  84c0                     test     al, al
006F8AB2  0f8591000000             jne      0x6f8b49
006F8AB8  8a44241c                 mov      al, byte ptr [esp + 0x1c]
006F8ABC  84c0                     test     al, al
006F8ABE  7410                     je       0x6f8ad0
006F8AC0  85db                     test     ebx, ebx
006F8AC2  740c                     je       0x6f8ad0
006F8AC4  57                       push     edi
006F8AC5  8bcb                     mov      ecx, ebx
006F8AC7  e8c40fe0ff               call     0x4f9a90
006F8ACC  84c0                     test     al, al
006F8ACE  7579                     jne      0x6f8b49
006F8AD0  8b06                     mov      eax, dword ptr [esi]
006F8AD2  8bce                     mov      ecx, esi
006F8AD4  ff502c                   call     dword ptr [eax + 0x2c]
006F8AD7  83f80f                   cmp      eax, 0xf
006F8ADA  7562                     jne      0x6f8b3e
006F8ADC  8a86d8060000             mov      al, byte ptr [esi + 0x6d8]
006F8AE2  84c0                     test     al, al
006F8AE4  7563                     jne      0x6f8b49
006F8AE6  8b8ec0060000             mov      ecx, dword ptr [esi + 0x6c0]
006F8AEC  8a81c30e0000             mov      al, byte ptr [ecx + 0xec3]
006F8AF2  84c0                     test     al, al
006F8AF4  7448                     je       0x6f8b3e
006F8AF6  83beac0000000b           cmp      dword ptr [esi + 0xac], 0xb
006F8AFD  753f                     jne      0x6f8b3e
006F8AFF  8bcf                     mov      ecx, edi
006F8B01  e85ad1efff               call     0x5f5c60
006F8B06  8b15e0718800             mov      edx, dword ptr [0x8871e0]
006F8B0C  dc9a08170000             fcomp    qword ptr [edx + 0x1708]
006F8B12  dfe0                     fnstsw   ax
006F8B14  f6c441                   test     ah, 0x41
006F8B17  7425                     je       0x6f8b3e
006F8B19  8b07                     mov      eax, dword ptr [edi]
006F8B1B  8bcf                     mov      ecx, edi
006F8B1D  ff502c                   call     dword ptr [eax + 0x2c]
006F8B20  83f806                   cmp      eax, 6
006F8B23  7519                     jne      0x6f8b3e
006F8B25  8b8f20050000             mov      ecx, dword ptr [edi + 0x520]
006F8B2B  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F8B31  50                       push     eax
006F8B32  8b11                     mov      edx, dword ptr [ecx]
006F8B34  ff9284000000             call     dword ptr [edx + 0x84]
006F8B3A  85c0                     test     eax, eax
006F8B3C  7f0b                     jg       0x6f8b49
006F8B3E  8b7f30                   mov      edi, dword ptr [edi + 0x30]
006F8B41  85ff                     test     edi, edi
006F8B43  0f85cefeffff             jne      0x6f8a17
006F8B49  85ed                     test     ebp, ebp
006F8B4B  7509                     jne      0x6f8b56
006F8B4D  5f                       pop      edi
006F8B4E  5e                       pop      esi
006F8B4F  5d                       pop      ebp
006F8B50  32c0                     xor      al, al
006F8B52  5b                       pop      ebx
006F8B53  c21c00                   ret      0x1c
006F8B56  8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
006F8B5A  55                       push     ebp
006F8B5B  32db                     xor      bl, bl
006F8B5D  8929                     mov      dword ptr [ecx], ebp
006F8B5F  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8B65  e8260fe0ff               call     0x4f9a90
006F8B6A  84c0                     test     al, al
006F8B6C  7474                     je       0x6f8be2
006F8B6E  6aff                     push     -1
006F8B70  8bce                     mov      ecx, esi
006F8B72  e8f9adffff               call     0x6f3970
006F8B77  85c0                     test     eax, eax
006F8B79  7c67                     jl       0x6f8be2
006F8B7B  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8B81  e8aa2be1ff               call     0x50b730
006F8B86  84c0                     test     al, al
006F8B88  7532                     jne      0x6f8bbc
006F8B8A  85f6                     test     esi, esi
006F8B8C  742e                     je       0x6f8bbc
006F8B8E  8b16                     mov      edx, dword ptr [esi]
006F8B90  8bce                     mov      ecx, esi
006F8B92  ff522c                   call     dword ptr [edx + 0x2c]
006F8B95  83f80f                   cmp      eax, 0xf
006F8B98  7522                     jne      0x6f8bbc
006F8B9A  8b06                     mov      eax, dword ptr [esi]
006F8B9C  8bce                     mov      ecx, esi
006F8B9E  ff502c                   call     dword ptr [eax + 0x2c]
006F8BA1  83e80f                   sub      eax, 0xf
006F8BA4  f7d8                     neg      eax
006F8BA6  1bc0                     sbb      eax, eax
006F8BA8  f7d0                     not      eax
006F8BAA  23c6                     and      eax, esi
006F8BAC  8b88c0060000             mov      ecx, dword ptr [eax + 0x6c0]
006F8BB2  8a81c30e0000             mov      al, byte ptr [ecx + 0xec3]
006F8BB8  84c0                     test     al, al
006F8BBA  7526                     jne      0x6f8be2
006F8BBC  8b16                     mov      edx, dword ptr [esi]
006F8BBE  8bce                     mov      ecx, esi
006F8BC0  ff9284000000             call     dword ptr [edx + 0x84]
006F8BC6  8a88c0060000             mov      cl, byte ptr [eax + 0x6c0]
006F8BCC  84c9                     test     cl, cl
006F8BCE  7512                     jne      0x6f8be2
006F8BD0  8a8698020000             mov      al, byte ptr [esi + 0x298]
006F8BD6  84c0                     test     al, al
006F8BD8  7508                     jne      0x6f8be2
006F8BDA  8a44241c                 mov      al, byte ptr [esp + 0x1c]
006F8BDE  84c0                     test     al, al
006F8BE0  7425                     je       0x6f8c07
006F8BE2  8b442428                 mov      eax, dword ptr [esp + 0x28]
006F8BE6  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
006F8BEA  8b542418                 mov      edx, dword ptr [esp + 0x18]
006F8BEE  6890eab000               push     0xb0ea90
006F8BF3  6aff                     push     -1
006F8BF5  50                       push     eax
006F8BF6  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F8BFA  55                       push     ebp
006F8BFB  51                       push     ecx
006F8BFC  52                       push     edx
006F8BFD  50                       push     eax
006F8BFE  8bce                     mov      ecx, esi
006F8C00  e89bf0ffff               call     0x6f7ca0
006F8C05  8ad8                     mov      bl, al
006F8C07  5f                       pop      edi
006F8C08  5e                       pop      esi
006F8C09  8ac3                     mov      al, bl
006F8C0B  5d                       pop      ebp
006F8C0C  5b                       pop      ebx
006F8C0D  c21c00                   ret      0x1c
006F8C10  83ec18                   sub      esp, 0x18
006F8C13  53                       push     ebx
006F8C14  56                       push     esi
006F8C15  8bf1                     mov      esi, ecx
006F8C17  57                       push     edi
006F8C18  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8C1E  e80d2be1ff               call     0x50b730
006F8C23  84c0                     test     al, al
006F8C25  0f85b8010000             jne      0x6f8de3
006F8C2B  8b861c020000             mov      eax, dword ptr [esi + 0x21c]
006F8C31  8b15e0718800             mov      edx, dword ptr [0x8871e0]
006F8C37  8b8084010000             mov      eax, dword ptr [eax + 0x184]
006F8C3D  8d0c80                   lea      ecx, [eax + eax*4]
006F8C40  c1e104                   shl      ecx, 4
006F8C43  8a841181150000           mov      al, byte ptr [ecx + edx + 0x1581]
006F8C4A  84c0                     test     al, al
006F8C4C  0f8491010000             je       0x6f8de3
006F8C52  8b5c2428                 mov      ebx, dword ptr [esp + 0x28]
006F8C56  b9e8f78700               mov      ecx, 0x87f7e8
006F8C5B  53                       push     ebx
006F8C5C  e83fcbe6ff               call     0x5657a0
006F8C61  8bf8                     mov      edi, eax
006F8C63  8b4744                   mov      eax, dword ptr [edi + 0x44]
006F8C66  83f8ff                   cmp      eax, -1
006F8C69  0f8474010000             je       0x6f8de3
006F8C6F  8b0d843da800             mov      ecx, dword ptr [0xa83d84]
006F8C75  8b1481                   mov      edx, dword ptr [ecx + eax*4]
006F8C78  8a82a8020000             mov      al, byte ptr [edx + 0x2a8]
006F8C7E  84c0                     test     al, al
006F8C80  0f845d010000             je       0x6f8de3
006F8C86  55                       push     ebp
006F8C87  8b2e                     mov      ebp, dword ptr [esi]
006F8C89  53                       push     ebx
006F8C8A  b9e8f78700               mov      ecx, 0x87f7e8
006F8C8F  e80ccbe6ff               call     0x5657a0
006F8C94  50                       push     eax
006F8C95  8bce                     mov      ecx, esi
006F8C97  ff95e4020000             call     dword ptr [ebp + 0x2e4]
006F8C9D  0fbf5302                 movsx    edx, word ptr [ebx + 2]
006F8CA1  0fbf0b                   movsx    ecx, word ptr [ebx]
006F8CA4  c1e208                   shl      edx, 8
006F8CA7  c1e108                   shl      ecx, 8
006F8CAA  81c280000000             add      edx, 0x80
006F8CB0  81c180000000             add      ecx, 0x80
006F8CB6  50                       push     eax
006F8CB7  89542418                 mov      dword ptr [esp + 0x18], edx
006F8CBB  8b16                     mov      edx, dword ptr [esi]
006F8CBD  8d442414                 lea      eax, [esp + 0x14]
006F8CC1  894c2414                 mov      dword ptr [esp + 0x14], ecx
006F8CC5  50                       push     eax
006F8CC6  8bce                     mov      ecx, esi
006F8CC8  c744242000000000         mov      dword ptr [esp + 0x20], 0
006F8CD0  ff9264010000             call     dword ptr [edx + 0x164]
006F8CD6  84c0                     test     al, al
006F8CD8  5d                       pop      ebp
006F8CD9  0f8404010000             je       0x6f8de3
006F8CDF  8b16                     mov      edx, dword ptr [esi]
006F8CE1  8bce                     mov      ecx, esi
006F8CE3  ff92f4030000             call     dword ptr [edx + 0x3f4]
006F8CE9  85c0                     test     eax, eax
006F8CEB  0f84f2000000             je       0x6f8de3
006F8CF1  8b00                     mov      eax, dword ptr [eax]
006F8CF3  85c0                     test     eax, eax
006F8CF5  0f84e8000000             je       0x6f8de3
006F8CFB  8b88ac000000             mov      ecx, dword ptr [eax + 0xac]
006F8D01  85c9                     test     ecx, ecx
006F8D03  0f84da000000             je       0x6f8de3
006F8D09  8b80a0000000             mov      eax, dword ptr [eax + 0xa0]
006F8D0F  85c0                     test     eax, eax
006F8D11  740e                     je       0x6f8d21
006F8D13  8a90a5020000             mov      dl, byte ptr [eax + 0x2a5]
006F8D19  84d2                     test     dl, dl
006F8D1B  0f84c2000000             je       0x6f8de3
006F8D21  8a8144010000             mov      al, byte ptr [ecx + 0x144]
006F8D27  84c0                     test     al, al
006F8D29  0f84b4000000             je       0x6f8de3
006F8D2F  8b4750                   mov      eax, dword ptr [edi + 0x50]
006F8D32  83f8ff                   cmp      eax, -1
006F8D35  0f84a8000000             je       0x6f8de3
006F8D3B  8b0d2c02a800             mov      ecx, dword ptr [0xa8022c]
006F8D41  8b1481                   mov      edx, dword ptr [ecx + eax*4]
006F8D44  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8D4A  52                       push     edx
006F8D4B  e8000de0ff               call     0x4f9a50
006F8D50  84c0                     test     al, al
006F8D52  0f858b000000             jne      0x6f8de3
006F8D58  0fbf3b                   movsx    edi, word ptr [ebx]
006F8D5B  0fbf5b02                 movsx    ebx, word ptr [ebx + 2]
006F8D5F  8b06                     mov      eax, dword ptr [esi]
006F8D61  8d4c2418                 lea      ecx, [esp + 0x18]
006F8D65  c1e708                   shl      edi, 8
006F8D68  c1e308                   shl      ebx, 8
006F8D6B  51                       push     ecx
006F8D6C  8bce                     mov      ecx, esi
006F8D6E  81c780000000             add      edi, 0x80
006F8D74  81c380000000             add      ebx, 0x80
006F8D7A  ff5048                   call     dword ptr [eax + 0x48]
006F8D7D  8b10                     mov      edx, dword ptr [eax]
006F8D7F  8b4804                   mov      ecx, dword ptr [eax + 4]
006F8D82  2bd7                     sub      edx, edi
006F8D84  2bcb                     sub      ecx, ebx
006F8D86  8954240c                 mov      dword ptr [esp + 0xc], edx
006F8D8A  8b5008                   mov      edx, dword ptr [eax + 8]
006F8D8D  894c2410                 mov      dword ptr [esp + 0x10], ecx
006F8D91  89542414                 mov      dword ptr [esp + 0x14], edx
006F8D95  db442410                 fild     dword ptr [esp + 0x10]
006F8D99  db442414                 fild     dword ptr [esp + 0x14]
006F8D9D  db44240c                 fild     dword ptr [esp + 0xc]
006F8DA1  83ec08                   sub      esp, 8
006F8DA4  d9c0                     fld      st(0)
006F8DA6  d8c9                     fmul     st(1)
006F8DA8  d9c2                     fld      st(2)
006F8DAA  d8cb                     fmul     st(3)
006F8DAC  dec1                     faddp    st(1)
006F8DAE  d9c3                     fld      st(3)
006F8DB0  d8cc                     fmul     st(4)
006F8DB2  dec1                     faddp    st(1)
006F8DB4  dd1c24                   fstp     qword ptr [esp]
006F8DB7  ddd8                     fstp     st(0)
006F8DB9  ddd8                     fstp     st(0)
006F8DBB  ddd8                     fstp     st(0)
006F8DBD  e87e1eddff               call     0x4cac40
006F8DC2  83c408                   add      esp, 8
006F8DC5  e836d10c00               call     0x7c5f00
006F8DCA  8bf8                     mov      edi, eax
006F8DCC  8b06                     mov      eax, dword ptr [esi]
006F8DCE  6a00                     push     0
006F8DD0  8bce                     mov      ecx, esi
006F8DD2  ff9068010000             call     dword ptr [eax + 0x168]
006F8DD8  2bc7                     sub      eax, edi
006F8DDA  5f                       pop      edi
006F8DDB  5e                       pop      esi
006F8DDC  5b                       pop      ebx
006F8DDD  83c418                   add      esp, 0x18
006F8DE0  c20400                   ret      4
006F8DE3  5f                       pop      edi
006F8DE4  5e                       pop      esi
006F8DE5  33c0                     xor      eax, eax
006F8DE7  5b                       pop      ebx
006F8DE8  83c418                   add      esp, 0x18
006F8DEB  c20400                   ret      4
006F8DEE  90                       nop      
006F8DEF  90                       nop      
006F8DF0  83ec5c                   sub      esp, 0x5c
006F8DF3  8b1534eca800             mov      edx, dword ptr [0xa8ec34]
006F8DF9  53                       push     ebx
006F8DFA  55                       push     ebp
006F8DFB  56                       push     esi
006F8DFC  57                       push     edi
006F8DFD  33ff                     xor      edi, edi
006F8DFF  83cdff                   or       ebp, 0xffffffff
006F8E02  8bf1                     mov      esi, ecx
006F8E04  42                       inc      edx
006F8E05  897c2420                 mov      dword ptr [esp + 0x20], edi
006F8E09  891534eca800             mov      dword ptr [0xa8ec34], edx
006F8E0F  8b06                     mov      eax, dword ptr [esi]
006F8E11  896c241c                 mov      dword ptr [esp + 0x1c], ebp
006F8E15  896c243c                 mov      dword ptr [esp + 0x3c], ebp
006F8E19  ff9084000000             call     dword ptr [eax + 0x84]
006F8E1F  8a88200d0000             mov      cl, byte ptr [eax + 0xd20]
006F8E25  eb1d                     jmp      0x6f8e44
006F8E27  90                       nop      
006F8E28  90                       nop      
006F8E29  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F8E2F  e8fc28e1ff               call     0x50b730
006F8E34  84c0                     test     al, al
006F8E36  740c                     je       0x6f8e44
006F8E38  5f                       pop      edi
006F8E39  5e                       pop      esi
006F8E3A  5d                       pop      ebp
006F8E3B  33c0                     xor      eax, eax
006F8E3D  5b                       pop      ebx
006F8E3E  83c45c                   add      esp, 0x5c
006F8E41  c20c00                   ret      0xc
006F8E44  8b5c2470                 mov      ebx, dword ptr [esp + 0x70]
006F8E48  f6c301                   test     bl, 1
006F8E4B  757b                     jne      0x6f8ec8
006F8E4D  8b16                     mov      edx, dword ptr [esi]
006F8E4F  8bce                     mov      ecx, esi
006F8E51  ff522c                   call     dword ptr [edx + 0x2c]
006F8E54  83f806                   cmp      eax, 6
006F8E57  746f                     je       0x6f8ec8
006F8E59  8b06                     mov      eax, dword ptr [esi]
006F8E5B  8bce                     mov      ecx, esi
006F8E5D  ff502c                   call     dword ptr [eax + 0x2c]
006F8E60  83f802                   cmp      eax, 2
006F8E63  7463                     je       0x6f8ec8
006F8E65  8b16                     mov      edx, dword ptr [esi]
006F8E67  8d442460                 lea      eax, [esp + 0x60]
006F8E6B  50                       push     eax
006F8E6C  8bce                     mov      ecx, esi
006F8E6E  ff5248                   call     dword ptr [edx + 0x48]
006F8E71  8bc8                     mov      ecx, eax
006F8E73  6a01                     push     1
006F8E75  8b01                     mov      eax, dword ptr [ecx]
006F8E77  99                       cdq      
006F8E78  81e2ff000000             and      edx, 0xff
006F8E7E  03c2                     add      eax, edx
006F8E80  c1f808                   sar      eax, 8
006F8E83  6689442444               mov      word ptr [esp + 0x44], ax
006F8E88  8b4104                   mov      eax, dword ptr [ecx + 4]
006F8E8B  99                       cdq      
006F8E8C  81e2ff000000             and      edx, 0xff
006F8E92  03c2                     add      eax, edx
006F8E94  8b16                     mov      edx, dword ptr [esi]
006F8E96  c1f808                   sar      eax, 8
006F8E99  6689442446               mov      word ptr [esp + 0x46], ax
006F8E9E  8b4c2444                 mov      ecx, dword ptr [esp + 0x44]
006F8EA2  894c2454                 mov      dword ptr [esp + 0x54], ecx
006F8EA6  8bce                     mov      ecx, esi
006F8EA8  ff9284000000             call     dword ptr [edx + 0x84]
006F8EAE  8b80b4050000             mov      eax, dword ptr [eax + 0x5b4]
006F8EB4  8d4c2454                 lea      ecx, [esp + 0x54]
006F8EB8  50                       push     eax
006F8EB9  51                       push     ecx
006F8EBA  b9e8f78700               mov      ecx, 0x87f7e8
006F8EBF  e86c43e7ff               call     0x56d230
006F8EC4  8944243c                 mov      dword ptr [esp + 0x3c], eax
006F8EC8  8b16                     mov      edx, dword ptr [esi]
006F8ECA  8bce                     mov      ecx, esi
006F8ECC  ff522c                   call     dword ptr [edx + 0x2c]
006F8ECF  83f80f                   cmp      eax, 0xf
006F8ED2  7530                     jne      0x6f8f04
006F8ED4  55                       push     ebp
006F8ED5  8bce                     mov      ecx, esi
006F8ED7  e894aaffff               call     0x6f3970
006F8EDC  85c0                     test     eax, eax
006F8EDE  7d0b                     jge      0x6f8eeb
006F8EE0  83e303                   and      ebx, 3
006F8EE3  81cb08400000             or       ebx, 0x4008
006F8EE9  eb3a                     jmp      0x6f8f25
006F8EEB  8b86c0060000             mov      eax, dword ptr [esi + 0x6c0]
006F8EF1  8a88c30e0000             mov      cl, byte ptr [eax + 0xec3]
006F8EF7  84c9                     test     cl, cl
006F8EF9  742e                     je       0x6f8f29
006F8EFB  83e3e7                   and      ebx, 0xffffffe7
006F8EFE  895c2470                 mov      dword ptr [esp + 0x70], ebx
006F8F02  eb25                     jmp      0x6f8f29
006F8F04  8b16                     mov      edx, dword ptr [esi]
006F8F06  8bce                     mov      ecx, esi
006F8F08  ff522c                   call     dword ptr [edx + 0x2c]
006F8F0B  83f801                   cmp      eax, 1
006F8F0E  7519                     jne      0x6f8f29
006F8F10  55                       push     ebp
006F8F11  8bce                     mov      ecx, esi
006F8F13  e858aaffff               call     0x6f3970
006F8F18  85c0                     test     eax, eax
006F8F1A  7d0d                     jge      0x6f8f29
006F8F1C  83e303                   and      ebx, 3
006F8F1F  81cb10400000             or       ebx, 0x4010
006F8F25  895c2470                 mov      dword ptr [esp + 0x70], ebx
006F8F29  f6c701                   test     bh, 1
006F8F2C  897c2414                 mov      dword ptr [esp + 0x14], edi
006F8F30  7408                     je       0x6f8f3a
006F8F32  c744241442800000         mov      dword ptr [esp + 0x14], 0x8042
006F8F3A  83e304                   and      ebx, 4
006F8F3D  740a                     je       0x6f8f49
006F8F3F  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F8F43  0c04                     or       al, 4
006F8F45  89442414                 mov      dword ptr [esp + 0x14], eax
006F8F49  8b442470                 mov      eax, dword ptr [esp + 0x70]
006F8F4D  a960ba0100               test     eax, 0x1ba60
006F8F52  7405                     je       0x6f8f59
006F8F54  834c241440               or       dword ptr [esp + 0x14], 0x40
006F8F59  a808                     test     al, 8
006F8F5B  740b                     je       0x6f8f68
006F8F5D  8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
006F8F61  80cd80                   or       ch, 0x80
006F8F64  894c2414                 mov      dword ptr [esp + 0x14], ecx
006F8F68  a850                     test     al, 0x50
006F8F6A  740a                     je       0x6f8f76
006F8F6C  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F8F70  0c02                     or       al, 2
006F8F72  89442414                 mov      dword ptr [esp + 0x14], eax
006F8F76  8b06                     mov      eax, dword ptr [esi]
006F8F78  8bce                     mov      ecx, esi
006F8F7A  ff9084000000             call     dword ptr [eax + 0x84]
006F8F80  8a88b0060000             mov      cl, byte ptr [eax + 0x6b0]
006F8F86  84c9                     test     cl, cl
006F8F88  741e                     je       0x6f8fa8
006F8F8A  8b9658040000             mov      edx, dword ptr [esi + 0x458]
006F8F90  8d8e58040000             lea      ecx, [esi + 0x458]
006F8F96  ff520c                   call     dword ptr [edx + 0xc]
006F8F99  8b8640040000             mov      eax, dword ptr [esi + 0x440]
006F8F9F  8d8e40040000             lea      ecx, [esi + 0x440]
006F8FA5  ff500c                   call     dword ptr [eax + 0xc]
006F8FA8  8b8e1c010000             mov      ecx, dword ptr [esi + 0x11c]
006F8FAE  c644241300               mov      byte ptr [esp + 0x13], 0
006F8FB3  3bcf                     cmp      ecx, edi
006F8FB5  7425                     je       0x6f8fdc
006F8FB7  8b11                     mov      edx, dword ptr [ecx]
006F8FB9  ff9284000000             call     dword ptr [edx + 0x84]
006F8FBF  8a88e4050000             mov      cl, byte ptr [eax + 0x5e4]
006F8FC5  84c9                     test     cl, cl
006F8FC7  7413                     je       0x6f8fdc
006F8FC9  8bce                     mov      ecx, esi
006F8FCB  e800415300               call     0xc2d0d0
006F8FD0  85c0                     test     eax, eax
006F8FD2  90                       nop      
006F8FD3  90                       nop      
006F8FD4  90                       nop      
006F8FD5  7405                     je       0x6f8fdc
006F8FD7  c644241301               mov      byte ptr [esp + 0x13], 1
006F8FDC  8a442470                 mov      al, byte ptr [esp + 0x70]
006F8FE0  a803                     test     al, 3
006F8FE2  0f84860b0000             je       0x6f9b6e
006F8FE8  33ff                     xor      edi, edi
006F8FEA  a801                     test     al, 1
006F8FEC  897c242c                 mov      dword ptr [esp + 0x2c], edi
006F8FF0  7405                     je       0x6f8ff7
006F8FF2  8b16                     mov      edx, dword ptr [esi]
006F8FF4  57                       push     edi
006F8FF5  eb1f                     jmp      0x6f9016
006F8FF7  a802                     test     al, 2
006F8FF9  7429                     je       0x6f9024
006F8FFB  83beac00000019           cmp      dword ptr [esi + 0xac], 0x19
006F9002  750e                     jne      0x6f9012
006F9004  8b06                     mov      eax, dword ptr [esi]
006F9006  6a02                     push     2
006F9008  8bce                     mov      ecx, esi
006F900A  ff901c030000             call     dword ptr [eax + 0x31c]
006F9010  eb0c                     jmp      0x6f901e
006F9012  8b16                     mov      edx, dword ptr [esi]
006F9014  6a01                     push     1
006F9016  8bce                     mov      ecx, esi
006F9018  ff921c030000             call     dword ptr [edx + 0x31c]
006F901E  8bf8                     mov      edi, eax
006F9020  897c242c                 mov      dword ptr [esp + 0x2c], edi
006F9024  55                       push     ebp
006F9025  8bce                     mov      ecx, esi
006F9027  e844a9ffff               call     0x6f3970
006F902C  85c0                     test     eax, eax
006F902E  7d12                     jge      0x6f9042
006F9030  83beac00000005           cmp      dword ptr [esi + 0xac], 5
006F9037  7509                     jne      0x6f9042
006F9039  bf00020000               mov      edi, 0x200
006F903E  897c242c                 mov      dword ptr [esp + 0x2c], edi
006F9042  8bc7                     mov      eax, edi
006F9044  99                       cdq      
006F9045  81e2ff000000             and      edx, 0xff
006F904B  03c2                     add      eax, edx
006F904D  c1f808                   sar      eax, 8
006F9050  85ff                     test     edi, edi
006F9052  89442438                 mov      dword ptr [esp + 0x38], eax
006F9056  0f85ec000000             jne      0x6f9148
006F905C  8b06                     mov      eax, dword ptr [esi]
006F905E  8bce                     mov      ecx, esi
006F9060  ff9084000000             call     dword ptr [eax + 0x84]
006F9066  8bc8                     mov      ecx, eax
006F9068  e813e80100               call     0x717880
006F906D  84c0                     test     al, al
006F906F  741f                     je       0x6f9090
006F9071  8b16                     mov      edx, dword ptr [esi]
006F9073  8bce                     mov      ecx, esi
006F9075  ff9284000000             call     dword ptr [edx + 0x84]
006F907B  8a88d50c0000             mov      cl, byte ptr [eax + 0xcd5]
006F9081  84c9                     test     cl, cl
006F9083  750b                     jne      0x6f9090
006F9085  8b8e38010000             mov      ecx, dword ptr [esi + 0x138]
006F908B  8b06                     mov      eax, dword ptr [esi]
006F908D  51                       push     ecx
006F908E  eb7e                     jmp      0x6f910e
006F9090  8b16                     mov      edx, dword ptr [esi]
006F9092  8bce                     mov      ecx, esi
006F9094  ff9284000000             call     dword ptr [edx + 0x84]
006F909A  8a88690d0000             mov      cl, byte ptr [eax + 0xd69]
