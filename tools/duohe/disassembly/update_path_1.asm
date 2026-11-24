0056C510 83ec54                   sub      esp, 0x54
0056C513 53                       push     ebx
0056C514 55                       push     ebp
0056C515 8be9                     mov      ebp, ecx
0056C517 83c8ff                   or       eax, 0xffffffff
0056C51A 89442414                 mov      dword ptr [esp + 0x14], eax
0056C51E 89442434                 mov      dword ptr [esp + 0x34], eax
0056C522 8b456c                   mov      eax, dword ptr [ebp + 0x6c]
0056C525 8b4d68                   mov      ecx, dword ptr [ebp + 0x68]
0056C528 56                       push     esi
0056C529 8b7514                   mov      esi, dword ptr [ebp + 0x14]
0056C52C 33db                     xor      ebx, ebx
0056C52E 8d1481                   lea      edx, [ecx + eax*4]
0056C531 895c244c                 mov      dword ptr [esp + 0x4c], ebx
0056C535 895c2450                 mov      dword ptr [esp + 0x50], ebx
0056C539 c644245401               mov      byte ptr [esp + 0x54], 1
0056C53E 885c2455                 mov      byte ptr [esp + 0x55], bl
0056C542 c744244880d57e00         mov      dword ptr [esp + 0x48], 0x7ed580
0056C54A 895c2458                 mov      dword ptr [esp + 0x58], ebx
0056C54E c744245c2c010000         mov      dword ptr [esp + 0x5c], 0x12c
0056C556 8b4608                   mov      eax, dword ptr [esi + 8]
0056C559 3bc3                     cmp      eax, ebx
0056C55B 57                       push     edi
0056C55C 896c2448                 mov      dword ptr [esp + 0x48], ebp
0056C560 8954242c                 mov      dword ptr [esp + 0x2c], edx
0056C564 7e18                     jle      0x56c57e
0056C566 33ff                     xor      edi, edi
0056C568 8b06                     mov      eax, dword ptr [esi]
0056C56A 8b1438                   mov      edx, dword ptr [eax + edi]
0056C56D 8d0c38                   lea      ecx, [eax + edi]
0056C570 ff520c                   call     dword ptr [edx + 0xc]
0056C573 8b4608                   mov      eax, dword ptr [esi + 8]
0056C576 43                       inc      ebx
0056C577 83c718                   add      edi, 0x18
0056C57A 3bd8                     cmp      ebx, eax
0056C57C 7cea                     jl       0x56c568
0056C57E 8d7518                   lea      esi, [ebp + 0x18]
0056C581 bf0d000000               mov      edi, 0xd
0056C586 8b06                     mov      eax, dword ptr [esi]
0056C588 85c0                     test     eax, eax
0056C58A 740f                     je       0x56c59b
0056C58C 50                       push     eax
0056C58D e8abc52500               call     0x7c8b3d
0056C592 83c404                   add      esp, 4
0056C595 c70600000000             mov      dword ptr [esi], 0
0056C59B 83c604                   add      esi, 4
0056C59E 4f                       dec      edi
0056C59F 75e5                     jne      0x56c586
0056C5A1 8b4568                   mov      eax, dword ptr [ebp + 0x68]
0056C5A4 8b5c242c                 mov      ebx, dword ptr [esp + 0x2c]
0056C5A8 3bc3                     cmp      eax, ebx
0056C5AA 730d                     jae      0x56c5b9
0056C5AC 66c740020000             mov      word ptr [eax + 2], 0
0056C5B2 83c004                   add      eax, 4
0056C5B5 3bc3                     cmp      eax, ebx
0056C5B7 72f3                     jb       0x56c5ac
0056C5B9 8b442454                 mov      eax, dword ptr [esp + 0x54]
0056C5BD 8b4c245c                 mov      ecx, dword ptr [esp + 0x5c]
0056C5C1 3bc8                     cmp      ecx, eax
0056C5C3 bf01000000               mov      edi, 1
0056C5C8 7c28                     jl       0x56c5f2
0056C5CA 8a4c2459                 mov      cl, byte ptr [esp + 0x59]
0056C5CE 84c9                     test     cl, cl
0056C5D0 7504                     jne      0x56c5d6
0056C5D2 85c0                     test     eax, eax
0056C5D4 7532                     jne      0x56c608
0056C5D6 8b4c2460                 mov      ecx, dword ptr [esp + 0x60]
0056C5DA 85c9                     test     ecx, ecx
0056C5DC 7e2a                     jle      0x56c608
0056C5DE 03c1                     add      eax, ecx
0056C5E0 6a00                     push     0
0056C5E2 50                       push     eax
0056C5E3 8b442454                 mov      eax, dword ptr [esp + 0x54]
0056C5E7 8d4c2454                 lea      ecx, [esp + 0x54]
0056C5EB ff5008                   call     dword ptr [eax + 8]
0056C5EE 84c0                     test     al, al
0056C5F0 7416                     je       0x56c608
0056C5F2 8b4c245c                 mov      ecx, dword ptr [esp + 0x5c]
0056C5F6 8bc1                     mov      eax, ecx
0056C5F8 41                       inc      ecx
0056C5F9 894c245c                 mov      dword ptr [esp + 0x5c], ecx
0056C5FD 8b4c2450                 mov      ecx, dword ptr [esp + 0x50]
0056C601 c7048107000000           mov      dword ptr [ecx + eax*4], 7
0056C608 8b7568                   mov      esi, dword ptr [ebp + 0x68]
0056C60B c744243000000000         mov      dword ptr [esp + 0x30], 0
0056C613 3bf3                     cmp      esi, ebx
0056C615 0f83a7000000             jae      0x56c6c2
0056C61B 8b5c243c                 mov      ebx, dword ptr [esp + 0x3c]
0056C61F 33c0                     xor      eax, eax
0056C621 8a06                     mov      al, byte ptr [esi]
0056C623 83f807                   cmp      eax, 7
0056C626 8944243c                 mov      dword ptr [esp + 0x3c], eax
0056C62A 0f8485000000             je       0x56c6b5
0056C630 66837e0200               cmp      word ptr [esi + 2], 0
0056C635 757e                     jne      0x56c6b5
0056C637 8d542430                 lea      edx, [esp + 0x30]
0056C63B 8bcd                     mov      ecx, ebp
0056C63D 52                       push     edx
0056C63E 57                       push     edi
0056C63F 56                       push     esi
0056C640 c7058cdeab0000000000     mov      dword ptr [0xabde8c], 0
0056C64A e841050000               call     0x56cb90
0056C64F 3bc3                     cmp      eax, ebx
0056C651 7e0e                     jle      0x56c661
0056C653 8bcf                     mov      ecx, edi
0056C655 8bd8                     mov      ebx, eax
0056C657 81e1ffff0000             and      ecx, 0xffff
0056C65D 894c241c                 mov      dword ptr [esp + 0x1c], ecx
0056C661 8b442454                 mov      eax, dword ptr [esp + 0x54]
0056C665 8b4c245c                 mov      ecx, dword ptr [esp + 0x5c]
0056C669 3bc8                     cmp      ecx, eax
0056C66B 7c28                     jl       0x56c695
0056C66D 8a4c2459                 mov      cl, byte ptr [esp + 0x59]
0056C671 84c9                     test     cl, cl
0056C673 7504                     jne      0x56c679
0056C675 85c0                     test     eax, eax
0056C677 7532                     jne      0x56c6ab
0056C679 8b4c2460                 mov      ecx, dword ptr [esp + 0x60]
0056C67D 85c9                     test     ecx, ecx
0056C67F 7e2a                     jle      0x56c6ab
0056C681 03c1                     add      eax, ecx
0056C683 6a00                     push     0
0056C685 50                       push     eax
0056C686 8b442454                 mov      eax, dword ptr [esp + 0x54]
0056C68A 8d4c2454                 lea      ecx, [esp + 0x54]
0056C68E ff5008                   call     dword ptr [eax + 8]
0056C691 84c0                     test     al, al
0056C693 7416                     je       0x56c6ab
0056C695 8b4c245c                 mov      ecx, dword ptr [esp + 0x5c]
0056C699 8b54243c                 mov      edx, dword ptr [esp + 0x3c]
0056C69D 8bc1                     mov      eax, ecx
0056C69F 41                       inc      ecx
0056C6A0 894c245c                 mov      dword ptr [esp + 0x5c], ecx
0056C6A4 8b4c2450                 mov      ecx, dword ptr [esp + 0x50]
0056C6A8 891481                   mov      dword ptr [ecx + eax*4], edx
0056C6AB 8b442430                 mov      eax, dword ptr [esp + 0x30]
0056C6AF 47                       inc      edi
0056C6B0 8d3486                   lea      esi, [esi + eax*4]
0056C6B3 eb03                     jmp      0x56c6b8
0056C6B5 83c604                   add      esi, 4
0056C6B8 3b74242c                 cmp      esi, dword ptr [esp + 0x2c]
0056C6BC 0f825dffffff             jb       0x56c61f
0056C6C2 81e7ffff0000             and      edi, 0xffff
0056C6C8 897d4c                   mov      dword ptr [ebp + 0x4c], edi
0056C6CB 8b4560                   mov      eax, dword ptr [ebp + 0x60]
0056C6CE 48                       dec      eax
0056C6CF 0f8811010000             js       0x56c7e6
0056C6D5 8bc8                     mov      ecx, eax
0056C6D7 c1e104                   shl      ecx, 4
0056C6DA 40                       inc      eax
0056C6DB 894c242c                 mov      dword ptr [esp + 0x2c], ecx
0056C6DF 89442428                 mov      dword ptr [esp + 0x28], eax
0056C6E3 8b5554                   mov      edx, dword ptr [ebp + 0x54]
0056C6E6 8a440a08                 mov      al, byte ptr [edx + ecx + 8]
0056C6EA 8d340a                   lea      esi, [edx + ecx]
0056C6ED 84c0                     test     al, al
0056C6EF 0f84d7000000             je       0x56c7cc
0056C6F5 8b85f8000000             mov      eax, dword ptr [ebp + 0xf8]
0056C6FB 8b8df4000000             mov      ecx, dword ptr [ebp + 0xf4]
0056C701 0fbf16                   movsx    edx, word ptr [esi]
0056C704 8d7c0801                 lea      edi, [eax + ecx + 1]
0056C708 0fbf4e02                 movsx    ecx, word ptr [esi + 2]
0056C70C 0fafcf                   imul     ecx, edi
0056C70F 03ca                     add      ecx, edx
0056C711 7904                     jns      0x56c717
0056C713 33c9                     xor      ecx, ecx
0056C715 eb0a                     jmp      0x56c721
0056C717 8b456c                   mov      eax, dword ptr [ebp + 0x6c]
0056C71A 3bc8                     cmp      ecx, eax
0056C71C 7c03                     jl       0x56c721
0056C71E 8d48ff                   lea      ecx, [eax - 1]
0056C721 0fbf5606                 movsx    edx, word ptr [esi + 6]
0056C725 8b5d68                   mov      ebx, dword ptr [ebp + 0x68]
0056C728 0fafd7                   imul     edx, edi
0056C72B 33c0                     xor      eax, eax
0056C72D 668b448b02               mov      ax, word ptr [ebx + ecx*4 + 2]
0056C732 0fbf4e04                 movsx    ecx, word ptr [esi + 4]
0056C736 03d1                     add      edx, ecx
0056C738 7904                     jns      0x56c73e
0056C73A 33d2                     xor      edx, edx
0056C73C eb0a                     jmp      0x56c748
0056C73E 8b4d6c                   mov      ecx, dword ptr [ebp + 0x6c]
0056C741 3bd1                     cmp      edx, ecx
0056C743 7c03                     jl       0x56c748
0056C745 8d51ff                   lea      edx, [ecx - 1]
0056C748 33c9                     xor      ecx, ecx
0056C74A 668b4c9302               mov      cx, word ptr [ebx + edx*4 + 2]
0056C74F 3bc8                     cmp      ecx, eax
0056C751 7479                     je       0x56c7cc
0056C753 7d06                     jge      0x56c75b
0056C755 8bd1                     mov      edx, ecx
0056C757 8bc8                     mov      ecx, eax
0056C759 8bc2                     mov      eax, edx
0056C75B 8bd8                     mov      ebx, eax
0056C75D 83e00f                   and      eax, 0xf
0056C760 c1e310                   shl      ebx, 0x10
0056C763 0bd9                     or       ebx, ecx
0056C765 83e10f                   and      ecx, 0xf
0056C768 c1e004                   shl      eax, 4
0056C76B 0bc1                     or       eax, ecx
0056C76D 8d1440                   lea      edx, [eax + eax*2]
0056C770 8b4514                   mov      eax, dword ptr [ebp + 0x14]
0056C773 8b08                     mov      ecx, dword ptr [eax]
0056C775 8d34d1                   lea      esi, [ecx + edx*8]
0056C778 8b54d110                 mov      edx, dword ptr [ecx + edx*8 + 0x10]
0056C77C 8b4e04                   mov      ecx, dword ptr [esi + 4]
0056C77F 8d42ff                   lea      eax, [edx - 1]
0056C782 85c0                     test     eax, eax
0056C784 7c0a                     jl       0x56c790
0056C786 3b19                     cmp      ebx, dword ptr [ecx]
0056C788 7442                     je       0x56c7cc
0056C78A 83c108                   add      ecx, 8
0056C78D 48                       dec      eax
0056C78E 79f6                     jns      0x56c786
0056C790 8b4e08                   mov      ecx, dword ptr [esi + 8]
0056C793 3bd1                     cmp      edx, ecx
0056C795 7c22                     jl       0x56c7b9
0056C797 8a460d                   mov      al, byte ptr [esi + 0xd]
0056C79A 84c0                     test     al, al
0056C79C 7504                     jne      0x56c7a2
0056C79E 85c9                     test     ecx, ecx
0056C7A0 752a                     jne      0x56c7cc
0056C7A2 8b4614                   mov      eax, dword ptr [esi + 0x14]
0056C7A5 85c0                     test     eax, eax
0056C7A7 7e23                     jle      0x56c7cc
0056C7A9 8b16                     mov      edx, dword ptr [esi]
0056C7AB 03c1                     add      eax, ecx
0056C7AD 6a00                     push     0
0056C7AF 50                       push     eax
0056C7B0 8bce                     mov      ecx, esi
0056C7B2 ff5208                   call     dword ptr [edx + 8]
0056C7B5 84c0                     test     al, al
0056C7B7 7413                     je       0x56c7cc
0056C7B9 8b4610                   mov      eax, dword ptr [esi + 0x10]
0056C7BC 8b5604                   mov      edx, dword ptr [esi + 4]
0056C7BF 8d4801                   lea      ecx, [eax + 1]
0056C7C2 894e10                   mov      dword ptr [esi + 0x10], ecx
0056C7C5 891cc2                   mov      dword ptr [edx + eax*8], ebx
0056C7C8 895cc204                 mov      dword ptr [edx + eax*8 + 4], ebx
0056C7CC 8b4c242c                 mov      ecx, dword ptr [esp + 0x2c]
0056C7D0 8b442428                 mov      eax, dword ptr [esp + 0x28]
0056C7D4 83e910                   sub      ecx, 0x10
0056C7D7 48                       dec      eax
0056C7D8 894c242c                 mov      dword ptr [esp + 0x2c], ecx
0056C7DC 89442428                 mov      dword ptr [esp + 0x28], eax
0056C7E0 0f85fdfeffff             jne      0x56c6e3
0056C7E6 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056C7E9 d1e0                     shl      eax, 1
0056C7EB 50                       push     eax
0056C7EC e826c62500               call     0x7c8e17
0056C7F1 8b4d4c                   mov      ecx, dword ptr [ebp + 0x4c]
0056C7F4 8bd8                     mov      ebx, eax
0056C7F6 83c404                   add      esp, 4
0056C7F9 33c0                     xor      eax, eax
0056C7FB 85c9                     test     ecx, ecx
0056C7FD 895c2444                 mov      dword ptr [esp + 0x44], ebx
0056C801 7e12                     jle      0x56c815
0056C803 8bcb                     mov      ecx, ebx
0056C805 66c7010000               mov      word ptr [ecx], 0
0056C80A 8b554c                   mov      edx, dword ptr [ebp + 0x4c]
0056C80D 40                       inc      eax
0056C80E 83c102                   add      ecx, 2
0056C811 3bc2                     cmp      eax, edx
0056C813 7cf0                     jl       0x56c805
0056C815 33ff                     xor      edi, edi
0056C817 8b4d14                   mov      ecx, dword ptr [ebp + 0x14]
0056C81A 8b01                     mov      eax, dword ptr [ecx]
0056C81C 03c7                     add      eax, edi
0056C81E 8b7010                   mov      esi, dword ptr [eax + 0x10]
0056C821 85f6                     test     esi, esi
0056C823 7e2c                     jle      0x56c851
0056C825 8b5004                   mov      edx, dword ptr [eax + 4]
0056C828 83c204                   add      edx, 4
0056C82B 8b0a                     mov      ecx, dword ptr [edx]
0056C82D 83c208                   add      edx, 8
0056C830 8bc1                     mov      eax, ecx
0056C832 81e1ffff0000             and      ecx, 0xffff
0056C838 c1e810                   shr      eax, 0x10
0056C83B 66ff044b                 inc      word ptr [ebx + ecx*2]
0056C83F 25ffff0000               and      eax, 0xffff
0056C844 66ff0443                 inc      word ptr [ebx + eax*2]
0056C848 8d0c4b                   lea      ecx, [ebx + ecx*2]
0056C84B 8d0443                   lea      eax, [ebx + eax*2]
0056C84E 4e                       dec      esi
0056C84F 75da                     jne      0x56c82b
0056C851 83c718                   add      edi, 0x18
0056C854 81ff00180000             cmp      edi, 0x1800
0056C85A 7cbb                     jl       0x56c817
0056C85C 8b554c                   mov      edx, dword ptr [ebp + 0x4c]
0056C85F c1e202                   shl      edx, 2
0056C862 52                       push     edx
0056C863 e8afc52500               call     0x7c8e17
0056C868 89442414                 mov      dword ptr [esp + 0x14], eax
0056C86C 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056C86F 83c404                   add      esp, 4
0056C872 c744242c00000000         mov      dword ptr [esp + 0x2c], 0
0056C87A 85c0                     test     eax, eax
0056C87C 7e2e                     jle      0x56c8ac
0056C87E 8b7c2410                 mov      edi, dword ptr [esp + 0x10]
0056C882 8bf3                     mov      esi, ebx
0056C884 33c0                     xor      eax, eax
0056C886 668b06                   mov      ax, word ptr [esi]
0056C889 d1e0                     shl      eax, 1
0056C88B 50                       push     eax
0056C88C e886c52500               call     0x7c8e17
0056C891 8907                     mov      dword ptr [edi], eax
0056C893 8b442430                 mov      eax, dword ptr [esp + 0x30]
0056C897 8b4d4c                   mov      ecx, dword ptr [ebp + 0x4c]
0056C89A 83c404                   add      esp, 4
0056C89D 40                       inc      eax
0056C89E 83c602                   add      esi, 2
0056C8A1 83c704                   add      edi, 4
0056C8A4 3bc1                     cmp      eax, ecx
0056C8A6 8944242c                 mov      dword ptr [esp + 0x2c], eax
0056C8AA 7cd8                     jl       0x56c884
0056C8AC 8b4d4c                   mov      ecx, dword ptr [ebp + 0x4c]
0056C8AF 33c0                     xor      eax, eax
0056C8B1 85c9                     test     ecx, ecx
0056C8B3 7e12                     jle      0x56c8c7
0056C8B5 8bcb                     mov      ecx, ebx
0056C8B7 66c7010000               mov      word ptr [ecx], 0
0056C8BC 8b554c                   mov      edx, dword ptr [ebp + 0x4c]
0056C8BF 40                       inc      eax
0056C8C0 83c102                   add      ecx, 2
0056C8C3 3bc2                     cmp      eax, edx
0056C8C5 7cf0                     jl       0x56c8b7
0056C8C7 33d2                     xor      edx, edx
0056C8C9 89542428                 mov      dword ptr [esp + 0x28], edx
0056C8CD 8b4d14                   mov      ecx, dword ptr [ebp + 0x14]
0056C8D0 8b01                     mov      eax, dword ptr [ecx]
0056C8D2 8b4c1010                 mov      ecx, dword ptr [eax + edx + 0x10]
0056C8D6 03c2                     add      eax, edx
0056C8D8 85c9                     test     ecx, ecx
0056C8DA 7e6a                     jle      0x56c946
0056C8DC 8b4004                   mov      eax, dword ptr [eax + 4]
0056C8DF 894c242c                 mov      dword ptr [esp + 0x2c], ecx
0056C8E3 83c004                   add      eax, 4
0056C8E6 89442418                 mov      dword ptr [esp + 0x18], eax
0056C8EA 8b542418                 mov      edx, dword ptr [esp + 0x18]
0056C8EE 8b7c2410                 mov      edi, dword ptr [esp + 0x10]
0056C8F2 33f6                     xor      esi, esi
0056C8F4 8b12                     mov      edx, dword ptr [edx]
0056C8F6 8bc2                     mov      eax, edx
0056C8F8 8bca                     mov      ecx, edx
0056C8FA 25ffff0000               and      eax, 0xffff
0056C8FF c1e910                   shr      ecx, 0x10
0056C902 668b3443                 mov      si, word ptr [ebx + eax*2]
0056C906 8b3c87                   mov      edi, dword ptr [edi + eax*4]
0056C909 66890c77                 mov      word ptr [edi + esi*2], cx
0056C90D 8b7c2410                 mov      edi, dword ptr [esp + 0x10]
0056C911 81e1ffff0000             and      ecx, 0xffff
0056C917 33f6                     xor      esi, esi
0056C919 668b344b                 mov      si, word ptr [ebx + ecx*2]
0056C91D 8b3c8f                   mov      edi, dword ptr [edi + ecx*4]
0056C920 66891477                 mov      word ptr [edi + esi*2], dx
0056C924 66ff0443                 inc      word ptr [ebx + eax*2]
0056C928 66ff044b                 inc      word ptr [ebx + ecx*2]
0056C92C 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0056C930 8b44242c                 mov      eax, dword ptr [esp + 0x2c]
0056C934 83c108                   add      ecx, 8
0056C937 48                       dec      eax
0056C938 894c2418                 mov      dword ptr [esp + 0x18], ecx
0056C93C 8944242c                 mov      dword ptr [esp + 0x2c], eax
0056C940 75a8                     jne      0x56c8ea
0056C942 8b542428                 mov      edx, dword ptr [esp + 0x28]
0056C946 83c218                   add      edx, 0x18
0056C949 81fa00180000             cmp      edx, 0x1800
0056C94F 89542428                 mov      dword ptr [esp + 0x28], edx
0056C953 0f8c74ffffff             jl       0x56c8cd
0056C959 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056C95C 50                       push     eax
0056C95D e8b5c42500               call     0x7c8e17
0056C962 8bf0                     mov      esi, eax
0056C964 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056C967 83c404                   add      esp, 4
0056C96A 33c9                     xor      ecx, ecx
0056C96C 85c0                     test     eax, eax
0056C96E 89742418                 mov      dword ptr [esp + 0x18], esi
0056C972 7e14                     jle      0x56c988
0056C974 8b542450                 mov      edx, dword ptr [esp + 0x50]
0056C978 41                       inc      ecx
0056C979 8a448afc                 mov      al, byte ptr [edx + ecx*4 - 4]
0056C97D 88440eff                 mov      byte ptr [esi + ecx - 1], al
0056C981 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056C984 3bc8                     cmp      ecx, eax
0056C986 7cec                     jl       0x56c974
0056C988 8b4d4c                   mov      ecx, dword ptr [ebp + 0x4c]
0056C98B d1e1                     shl      ecx, 1
0056C98D 51                       push     ecx
0056C98E e884c42500               call     0x7c8e17
0056C993 89442430                 mov      dword ptr [esp + 0x30], eax
0056C997 bf94a58200               mov      edi, 0x82a594
0056C99C 8d4518                   lea      eax, [ebp + 0x18]
0056C99F 83c404                   add      esp, 4
0056C9A2 897c2428                 mov      dword ptr [esp + 0x28], edi
0056C9A6 89442424                 mov      dword ptr [esp + 0x24], eax
0056C9AA 8b554c                   mov      edx, dword ptr [ebp + 0x4c]
0056C9AD c744241402000000         mov      dword ptr [esp + 0x14], 2
0056C9B5 d1e2                     shl      edx, 1
0056C9B7 52                       push     edx
0056C9B8 e85ac42500               call     0x7c8e17
0056C9BD 8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
0056C9C1 83c404                   add      esp, 4
0056C9C4 89442420                 mov      dword ptr [esp + 0x20], eax
0056C9C8 8901                     mov      dword ptr [ecx], eax
0056C9CA 8b554c                   mov      edx, dword ptr [ebp + 0x4c]
0056C9CD 33c9                     xor      ecx, ecx
0056C9CF 85d2                     test     edx, edx
0056C9D1 7e22                     jle      0x56c9f5
0056C9D3 8bf0                     mov      esi, eax
0056C9D5 8b442418                 mov      eax, dword ptr [esp + 0x18]
0056C9D9 33d2                     xor      edx, edx
0056C9DB 8a1401                   mov      dl, byte ptr [ecx + eax]
0056C9DE 33c0                     xor      eax, eax
0056C9E0 833c9701                 cmp      dword ptr [edi + edx*4], 1
0056C9E4 0f95c0                   setne    al
0056C9E7 668906                   mov      word ptr [esi], ax
0056C9EA 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056C9ED 41                       inc      ecx
0056C9EE 83c602                   add      esi, 2
0056C9F1 3bc8                     cmp      ecx, eax
0056C9F3 7ce0                     jl       0x56c9d5
0056C9F5 8b4d4c                   mov      ecx, dword ptr [ebp + 0x4c]
0056C9F8 33c0                     xor      eax, eax
0056C9FA 85c9                     test     ecx, ecx
0056C9FC 89442438                 mov      dword ptr [esp + 0x38], eax
0056CA00 0f8eda000000             jle      0x56cae0
0056CA06 8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
0056CA0A 894c243c                 mov      dword ptr [esp + 0x3c], ecx
0056CA0E 66833900                 cmp      word ptr [ecx], 0
0056CA12 0f85b1000000             jne      0x56cac9
0056CA18 8b54242c                 mov      edx, dword ptr [esp + 0x2c]
0056CA1C be01000000               mov      esi, 1
0056CA21 668902                   mov      word ptr [edx], ax
0056CA24 668b542414               mov      dx, word ptr [esp + 0x14]
0056CA29 668911                   mov      word ptr [ecx], dx
0056CA2C 8b542418                 mov      edx, dword ptr [esp + 0x18]
0056CA30 33c9                     xor      ecx, ecx
0056CA32 8a0c10                   mov      cl, byte ptr [eax + edx]
0056CA35 8b048f                   mov      eax, dword ptr [edi + ecx*4]
0056CA38 89442440                 mov      dword ptr [esp + 0x40], eax
0056CA3C 8b4c242c                 mov      ecx, dword ptr [esp + 0x2c]
0056CA40 8b442410                 mov      eax, dword ptr [esp + 0x10]
0056CA44 4e                       dec      esi
0056CA45 8d1471                   lea      edx, [ecx + esi*2]
0056CA48 33c9                     xor      ecx, ecx
0056CA4A 668b0a                   mov      cx, word ptr [edx]
0056CA4D 8b3c88                   mov      edi, dword ptr [eax + ecx*4]
0056CA50 33c0                     xor      eax, eax
0056CA52 668b044b                 mov      ax, word ptr [ebx + ecx*2]
0056CA56 8bc8                     mov      ecx, eax
0056CA58 49                       dec      ecx
0056CA59 7855                     js       0x56cab0
0056CA5B 8b6c2428                 mov      ebp, dword ptr [esp + 0x28]
0056CA5F 8d3c4f                   lea      edi, [edi + ecx*2]
0056CA62 41                       inc      ecx
0056CA63 894c2434                 mov      dword ptr [esp + 0x34], ecx
0056CA67 8b5c2418                 mov      ebx, dword ptr [esp + 0x18]
0056CA6B 33c9                     xor      ecx, ecx
0056CA6D 668b0f                   mov      cx, word ptr [edi]
0056CA70 33c0                     xor      eax, eax
0056CA72 8a0419                   mov      al, byte ptr [ecx + ebx]
0056CA75 8b5c2440                 mov      ebx, dword ptr [esp + 0x40]
0056CA79 395c8500                 cmp      dword ptr [ebp + eax*4], ebx
0056CA7D 751b                     jne      0x56ca9a
0056CA7F 8b442420                 mov      eax, dword ptr [esp + 0x20]
0056CA83 66833c4800               cmp      word ptr [eax + ecx*2], 0
0056CA88 7510                     jne      0x56ca9a
0056CA8A 668b5c2414               mov      bx, word ptr [esp + 0x14]
0056CA8F 66890a                   mov      word ptr [edx], cx
0056CA92 46                       inc      esi
0056CA93 83c202                   add      edx, 2
0056CA96 66891c48                 mov      word ptr [eax + ecx*2], bx
0056CA9A 8b442434                 mov      eax, dword ptr [esp + 0x34]
0056CA9E 83ef02                   sub      edi, 2
0056CAA1 48                       dec      eax
0056CAA2 89442434                 mov      dword ptr [esp + 0x34], eax
0056CAA6 75bf                     jne      0x56ca67
0056CAA8 8b5c2444                 mov      ebx, dword ptr [esp + 0x44]
0056CAAC 8b6c2448                 mov      ebp, dword ptr [esp + 0x48]
0056CAB0 85f6                     test     esi, esi
0056CAB2 7588                     jne      0x56ca3c
0056CAB4 8b442414                 mov      eax, dword ptr [esp + 0x14]
0056CAB8 8b7c2428                 mov      edi, dword ptr [esp + 0x28]
0056CABC 8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
0056CAC0 40                       inc      eax
0056CAC1 89442414                 mov      dword ptr [esp + 0x14], eax
0056CAC5 8b442438                 mov      eax, dword ptr [esp + 0x38]
0056CAC9 8b554c                   mov      edx, dword ptr [ebp + 0x4c]
0056CACC 40                       inc      eax
0056CACD 83c102                   add      ecx, 2
0056CAD0 3bc2                     cmp      eax, edx
0056CAD2 89442438                 mov      dword ptr [esp + 0x38], eax
0056CAD6 894c243c                 mov      dword ptr [esp + 0x3c], ecx
0056CADA 0f8c2effffff             jl       0x56ca0e
0056CAE0 8b542424                 mov      edx, dword ptr [esp + 0x24]
0056CAE4 8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
0056CAE8 83c720                   add      edi, 0x20
0056CAEB 83c204                   add      edx, 4
0056CAEE 81ff34a78200             cmp      edi, 0x82a734
0056CAF4 66c701ffff               mov      word ptr [ecx], 0xffff
0056CAF9 89542424                 mov      dword ptr [esp + 0x24], edx
0056CAFD 897c2428                 mov      dword ptr [esp + 0x28], edi
0056CB01 0f8ca3feffff             jl       0x56c9aa
0056CB07 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056CB0A 33f6                     xor      esi, esi
0056CB0C 85c0                     test     eax, eax
0056CB0E 7e1a                     jle      0x56cb2a
0056CB10 8b7c2410                 mov      edi, dword ptr [esp + 0x10]
0056CB14 8b17                     mov      edx, dword ptr [edi]
0056CB16 52                       push     edx
0056CB17 e821c02500               call     0x7c8b3d
0056CB1C 8b454c                   mov      eax, dword ptr [ebp + 0x4c]
0056CB1F 83c404                   add      esp, 4
0056CB22 46                       inc      esi
0056CB23 83c704                   add      edi, 4
0056CB26 3bf0                     cmp      esi, eax
0056CB28 7cea                     jl       0x56cb14
0056CB2A 8b442418                 mov      eax, dword ptr [esp + 0x18]
0056CB2E 50                       push     eax
0056CB2F e809c02500               call     0x7c8b3d
0056CB34 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056CB38 51                       push     ecx
0056CB39 e8ffbf2500               call     0x7c8b3d
0056CB3E 53                       push     ebx
0056CB3F e8f9bf2500               call     0x7c8b3d
0056CB44 8b542438                 mov      edx, dword ptr [esp + 0x38]
0056CB48 52                       push     edx
0056CB49 e8efbf2500               call     0x7c8b3d
0056CB4E 8b442460                 mov      eax, dword ptr [esp + 0x60]
0056CB52 83c410                   add      esp, 0x10
0056CB55 85c0                     test     eax, eax
0056CB57 5f                       pop      edi
0056CB58 5e                       pop      esi
0056CB59 5d                       pop      ebp
0056CB5A c744244060d57e00         mov      dword ptr [esp + 0x40], 0x7ed560
0056CB62 5b                       pop      ebx
0056CB63 7411                     je       0x56cb76
0056CB65 8a4c2449                 mov      cl, byte ptr [esp + 0x49]
0056CB69 84c9                     test     cl, cl
0056CB6B 7409                     je       0x56cb76
0056CB6D 50                       push     eax
0056CB6E e8cabf2500               call     0x7c8b3d
0056CB73 83c404                   add      esp, 4
0056CB76 8b44240c                 mov      eax, dword ptr [esp + 0xc]
0056CB7A 83c454                   add      esp, 0x54
0056CB7D c3                       ret      
0056CB7E 90                       nop      
0056CB7F 90                       nop      
0056CB80 8b09                     mov      ecx, dword ptr [ecx]
0056CB82 8bc1                     mov      eax, ecx
0056CB84 83e10f                   and      ecx, 0xf
0056CB87 c1e80c                   shr      eax, 0xc
0056CB8A 83e00f                   and      eax, 0xf
0056CB8D 0bc1                     or       eax, ecx
0056CB8F c3                       ret      
0056CB90 83ec24                   sub      esp, 0x24
0056CB93 53                       push     ebx
0056CB94 8b5c242c                 mov      ebx, dword ptr [esp + 0x2c]
0056CB98 33c0                     xor      eax, eax
0056CB9A 55                       push     ebp
0056CB9B 8a03                     mov      al, byte ptr [ebx]
0056CB9D 56                       push     esi
0056CB9E 57                       push     edi
0056CB9F 8bf8                     mov      edi, eax
0056CBA1 83ff06                   cmp      edi, 6
0056CBA4 894c2414                 mov      dword ptr [esp + 0x14], ecx
0056CBA8 0f94442413               sete     byte ptr [esp + 0x13]
0056CBAD 33c9                     xor      ecx, ecx
0056CBAF 8beb                     mov      ebp, ebx
0056CBB1 8a4b01                   mov      cl, byte ptr [ebx + 1]
0056CBB4 8bf3                     mov      esi, ebx
0056CBB6 897c2420                 mov      dword ptr [esp + 0x20], edi
0056CBBA 894c2418                 mov      dword ptr [esp + 0x18], ecx
0056CBBE 33c0                     xor      eax, eax
0056CBC0 8a4501                   mov      al, byte ptr [ebp + 1]
0056CBC3 2bc1                     sub      eax, ecx
0056CBC5 99                       cdq      
0056CBC6 33c2                     xor      eax, edx
0056CBC8 2bc2                     sub      eax, edx
0056CBCA 83f802                   cmp      eax, 2
0056CBCD 7d1a                     jge      0x56cbe9
0056CBCF 668b4c243c               mov      cx, word ptr [esp + 0x3c]
0056CBD4 33d2                     xor      edx, edx
0056CBD6 66894d02                 mov      word ptr [ebp + 2], cx
0056CBDA 8a55fc                   mov      dl, byte ptr [ebp - 4]
0056CBDD 33c9                     xor      ecx, ecx
0056CBDF 8a4d01                   mov      cl, byte ptr [ebp + 1]
0056CBE2 83ed04                   sub      ebp, 4
0056CBE5 3bd7                     cmp      edx, edi
0056CBE7 74d5                     je       0x56cbbe
0056CBE9 33ff                     xor      edi, edi
0056CBEB 894c2418                 mov      dword ptr [esp + 0x18], ecx
0056CBEF 668b7d02                 mov      di, word ptr [ebp + 2]
0056CBF3 85ff                     test     edi, edi
0056CBF5 897c241c                 mov      dword ptr [esp + 0x1c], edi
0056CBF9 0f84c1000000             je       0x56ccc0
0056CBFF 33c0                     xor      eax, eax
0056CC01 8a4501                   mov      al, byte ptr [ebp + 1]
0056CC04 2bc1                     sub      eax, ecx
0056CC06 99                       cdq      
0056CC07 33c2                     xor      eax, edx
0056CC09 2bc2                     sub      eax, edx
0056CC0B 83f802                   cmp      eax, 2
0056CC0E 7c0c                     jl       0x56cc1c
0056CC10 8a442413                 mov      al, byte ptr [esp + 0x13]
0056CC14 84c0                     test     al, al
0056CC16 0f84a4000000             je       0x56ccc0
0056CC1C 3b3d8cdeab00             cmp      edi, dword ptr [0xabde8c]
0056CC22 0f8498000000             je       0x56ccc0
0056CC28 8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
0056CC2C 81e1ffff0000             and      ecx, 0xffff
0056CC32 3bf9                     cmp      edi, ecx
0056CC34 0f8486000000             je       0x56ccc0
0056CC3A 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056CC3E 8bd8                     mov      ebx, eax
0056CC40 83e00f                   and      eax, 0xf
0056CC43 c1e310                   shl      ebx, 0x10
0056CC46 0bd9                     or       ebx, ecx
0056CC48 83e10f                   and      ecx, 0xf
0056CC4B c1e004                   shl      eax, 4
0056CC4E 0bc1                     or       eax, ecx
0056CC50 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056CC54 8b5114                   mov      edx, dword ptr [ecx + 0x14]
0056CC57 8d0440                   lea      eax, [eax + eax*2]
0056CC5A 8b0a                     mov      ecx, dword ptr [edx]
0056CC5C 8b54c110                 mov      edx, dword ptr [ecx + eax*8 + 0x10]
0056CC60 8d3cc1                   lea      edi, [ecx + eax*8]
0056CC63 8d42ff                   lea      eax, [edx - 1]
0056CC66 85c0                     test     eax, eax
0056CC68 8b4f04                   mov      ecx, dword ptr [edi + 4]
0056CC6B 7c0a                     jl       0x56cc77
0056CC6D 3b19                     cmp      ebx, dword ptr [ecx]
0056CC6F 7442                     je       0x56ccb3
0056CC71 83c108                   add      ecx, 8
0056CC74 48                       dec      eax
0056CC75 79f6                     jns      0x56cc6d
0056CC77 8b4f08                   mov      ecx, dword ptr [edi + 8]
0056CC7A 3bd1                     cmp      edx, ecx
0056CC7C 7c22                     jl       0x56cca0
0056CC7E 8a470d                   mov      al, byte ptr [edi + 0xd]
0056CC81 84c0                     test     al, al
0056CC83 7504                     jne      0x56cc89
0056CC85 85c9                     test     ecx, ecx
0056CC87 752a                     jne      0x56ccb3
0056CC89 8b4714                   mov      eax, dword ptr [edi + 0x14]
0056CC8C 85c0                     test     eax, eax
0056CC8E 7e23                     jle      0x56ccb3
0056CC90 8b17                     mov      edx, dword ptr [edi]
0056CC92 03c1                     add      eax, ecx
0056CC94 6a00                     push     0
0056CC96 50                       push     eax
0056CC97 8bcf                     mov      ecx, edi
0056CC99 ff5208                   call     dword ptr [edx + 8]
0056CC9C 84c0                     test     al, al
0056CC9E 7413                     je       0x56ccb3
0056CCA0 8b4710                   mov      eax, dword ptr [edi + 0x10]
0056CCA3 8b5704                   mov      edx, dword ptr [edi + 4]
0056CCA6 8d4801                   lea      ecx, [eax + 1]
0056CCA9 894f10                   mov      dword ptr [edi + 0x10], ecx
0056CCAC 891cc2                   mov      dword ptr [edx + eax*8], ebx
0056CCAF 895cc204                 mov      dword ptr [edx + eax*8 + 4], ebx
0056CCB3 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056CCB7 8b5c2438                 mov      ebx, dword ptr [esp + 0x38]
0056CCBB a38cdeab00               mov      dword ptr [0xabde8c], eax
0056CCC0 8b442420                 mov      eax, dword ptr [esp + 0x20]
0056CCC4 33c9                     xor      ecx, ecx
0056CCC6 8a0b                     mov      cl, byte ptr [ebx]
0056CCC8 3bc8                     cmp      ecx, eax
0056CCCA 7533                     jne      0x56ccff
0056CCCC 8b7c243c                 mov      edi, dword ptr [esp + 0x3c]
0056CCD0 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0056CCD4 8bd8                     mov      ebx, eax
0056CCD6 33c0                     xor      eax, eax
0056CCD8 8a4601                   mov      al, byte ptr [esi + 1]
0056CCDB 2bc1                     sub      eax, ecx
0056CCDD 99                       cdq      
0056CCDE 33c2                     xor      eax, edx
0056CCE0 2bc2                     sub      eax, edx
0056CCE2 83f804                   cmp      eax, 4
0056CCE5 7d18                     jge      0x56ccff
0056CCE7 33c9                     xor      ecx, ecx
0056CCE9 66897e02                 mov      word ptr [esi + 2], di
0056CCED 8a4e01                   mov      cl, byte ptr [esi + 1]
0056CCF0 83c604                   add      esi, 4
0056CCF3 33d2                     xor      edx, edx
0056CCF5 894c2418                 mov      dword ptr [esp + 0x18], ecx
0056CCF9 8a16                     mov      dl, byte ptr [esi]
0056CCFB 3bd3                     cmp      edx, ebx
0056CCFD 74d7                     je       0x56ccd6
0056CCFF 33ff                     xor      edi, edi
0056CD01 668b7e02                 mov      di, word ptr [esi + 2]
0056CD05 85ff                     test     edi, edi
0056CD07 897c241c                 mov      dword ptr [esp + 0x1c], edi
0056CD0B 0f84c1000000             je       0x56cdd2
0056CD11 8b542418                 mov      edx, dword ptr [esp + 0x18]
0056CD15 33c0                     xor      eax, eax
0056CD17 8a4601                   mov      al, byte ptr [esi + 1]
0056CD1A 2bc2                     sub      eax, edx
0056CD1C 99                       cdq      
0056CD1D 33c2                     xor      eax, edx
0056CD1F 2bc2                     sub      eax, edx
0056CD21 83f802                   cmp      eax, 2
0056CD24 7c0c                     jl       0x56cd32
0056CD26 8a442413                 mov      al, byte ptr [esp + 0x13]
0056CD2A 84c0                     test     al, al
0056CD2C 0f84a0000000             je       0x56cdd2
0056CD32 3b3d8cdeab00             cmp      edi, dword ptr [0xabde8c]
0056CD38 0f8494000000             je       0x56cdd2
0056CD3E 8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
0056CD42 81e1ffff0000             and      ecx, 0xffff
0056CD48 3bf9                     cmp      edi, ecx
0056CD4A 0f8482000000             je       0x56cdd2
0056CD50 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056CD54 8bd8                     mov      ebx, eax
0056CD56 83e00f                   and      eax, 0xf
0056CD59 c1e310                   shl      ebx, 0x10
0056CD5C 0bd9                     or       ebx, ecx
0056CD5E 83e10f                   and      ecx, 0xf
0056CD61 c1e004                   shl      eax, 4
0056CD64 0bc1                     or       eax, ecx
0056CD66 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056CD6A 8b5114                   mov      edx, dword ptr [ecx + 0x14]
0056CD6D 8d0440                   lea      eax, [eax + eax*2]
0056CD70 8b0a                     mov      ecx, dword ptr [edx]
0056CD72 8b54c110                 mov      edx, dword ptr [ecx + eax*8 + 0x10]
0056CD76 8d3cc1                   lea      edi, [ecx + eax*8]
0056CD79 8d42ff                   lea      eax, [edx - 1]
0056CD7C 85c0                     test     eax, eax
0056CD7E 8b4f04                   mov      ecx, dword ptr [edi + 4]
0056CD81 7c0a                     jl       0x56cd8d
0056CD83 3b19                     cmp      ebx, dword ptr [ecx]
0056CD85 7442                     je       0x56cdc9
0056CD87 83c108                   add      ecx, 8
0056CD8A 48                       dec      eax
0056CD8B 79f6                     jns      0x56cd83
0056CD8D 8b4f08                   mov      ecx, dword ptr [edi + 8]
0056CD90 3bd1                     cmp      edx, ecx
0056CD92 7c22                     jl       0x56cdb6
0056CD94 8a470d                   mov      al, byte ptr [edi + 0xd]
0056CD97 84c0                     test     al, al
0056CD99 7504                     jne      0x56cd9f
0056CD9B 85c9                     test     ecx, ecx
0056CD9D 752a                     jne      0x56cdc9
0056CD9F 8b4714                   mov      eax, dword ptr [edi + 0x14]
0056CDA2 85c0                     test     eax, eax
0056CDA4 7e23                     jle      0x56cdc9
0056CDA6 8b17                     mov      edx, dword ptr [edi]
0056CDA8 03c1                     add      eax, ecx
0056CDAA 6a00                     push     0
0056CDAC 50                       push     eax
0056CDAD 8bcf                     mov      ecx, edi
0056CDAF ff5208                   call     dword ptr [edx + 8]
0056CDB2 84c0                     test     al, al
0056CDB4 7413                     je       0x56cdc9
0056CDB6 8b4710                   mov      eax, dword ptr [edi + 0x10]
0056CDB9 8b5704                   mov      edx, dword ptr [edi + 4]
0056CDBC 8d4801                   lea      ecx, [eax + 1]
0056CDBF 894f10                   mov      dword ptr [edi + 0x10], ecx
0056CDC2 891cc2                   mov      dword ptr [edx + eax*8], ebx
0056CDC5 895cc204                 mov      dword ptr [edx + eax*8 + 4], ebx
0056CDC9 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056CDCD a38cdeab00               mov      dword ptr [0xabde8c], eax
0056CDD2 8b542438                 mov      edx, dword ptr [esp + 0x38]
0056CDD6 8bc6                     mov      eax, esi
0056CDD8 2bc5                     sub      eax, ebp
0056CDDA 8bce                     mov      ecx, esi
0056CDDC c1f802                   sar      eax, 2
0056CDDF 48                       dec      eax
0056CDE0 2bca                     sub      ecx, edx
0056CDE2 8b542440                 mov      edx, dword ptr [esp + 0x40]
0056CDE6 89442418                 mov      dword ptr [esp + 0x18], eax
0056CDEA 33c0                     xor      eax, eax
0056CDEC 83c504                   add      ebp, 4
0056CDEF c1f902                   sar      ecx, 2
0056CDF2 89442424                 mov      dword ptr [esp + 0x24], eax
0056CDF6 89442428                 mov      dword ptr [esp + 0x28], eax
0056CDFA 8b442414                 mov      eax, dword ptr [esp + 0x14]
0056CDFE 49                       dec      ecx
0056CDFF 890a                     mov      dword ptr [edx], ecx
0056CE01 83ee04                   sub      esi, 4
0056CE04 8b88f8000000             mov      ecx, dword ptr [eax + 0xf8]
0056CE0A 8b90f4000000             mov      edx, dword ptr [eax + 0xf4]
0056CE10 8bfd                     mov      edi, ebp
0056CE12 8d441101                 lea      eax, [ecx + edx + 1]
0056CE16 8d148504000000           lea      edx, [eax*4 + 4]
0056CE1D c1e002                   shl      eax, 2
0056CE20 8954241c                 mov      dword ptr [esp + 0x1c], edx
0056CE24 2bfa                     sub      edi, edx
0056CE26 8d4c28fc                 lea      ecx, [eax + ebp - 4]
0056CE2A 03d6                     add      edx, esi
0056CE2C 894c2430                 mov      dword ptr [esp + 0x30], ecx
0056CE30 8bce                     mov      ecx, esi
0056CE32 2bc8                     sub      ecx, eax
0056CE34 89442438                 mov      dword ptr [esp + 0x38], eax
0056CE38 83c104                   add      ecx, 4
0056CE3B 8954242c                 mov      dword ptr [esp + 0x2c], edx
0056CE3F 3bf9                     cmp      edi, ecx
0056CE41 894c2440                 mov      dword ptr [esp + 0x40], ecx
0056CE45 0f874b010000             ja       0x56cf96
0056CE4B 8b542440                 mov      edx, dword ptr [esp + 0x40]
0056CE4F 33db                     xor      ebx, ebx
0056CE51 668b5f02                 mov      bx, word ptr [edi + 2]
0056CE55 8d42fc                   lea      eax, [edx - 4]
0056CE58 3bf8                     cmp      edi, eax
0056CE5A 7309                     jae      0x56ce65
0056CE5C 8b44241c                 mov      eax, dword ptr [esp + 0x1c]
0056CE60 8d3438                   lea      esi, [eax + edi]
0056CE63 eb13                     jmp      0x56ce78
0056CE65 7509                     jne      0x56ce70
0056CE67 8b4c2438                 mov      ecx, dword ptr [esp + 0x38]
0056CE6B 8d3439                   lea      esi, [ecx + edi]
0056CE6E eb08                     jmp      0x56ce78
0056CE70 8b542438                 mov      edx, dword ptr [esp + 0x38]
0056CE74 8d743afc                 lea      esi, [edx + edi - 4]
0056CE78 85db                     test     ebx, ebx
0056CE7A 7554                     jne      0x56ced0
0056CE7C 8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
0056CE80 33c0                     xor      eax, eax
0056CE82 8a07                     mov      al, byte ptr [edi]
0056CE84 3bc1                     cmp      eax, ecx
0056CE86 0f85fd000000             jne      0x56cf89
0056CE8C 33c9                     xor      ecx, ecx
0056CE8E 33c0                     xor      eax, eax
0056CE90 8a4e01                   mov      cl, byte ptr [esi + 1]
0056CE93 8a4701                   mov      al, byte ptr [edi + 1]
0056CE96 2bc1                     sub      eax, ecx
0056CE98 99                       cdq      
0056CE99 33c2                     xor      eax, edx
0056CE9B 2bc2                     sub      eax, edx
0056CE9D 83f802                   cmp      eax, 2
0056CEA0 0f8de3000000             jge      0x56cf89
0056CEA6 8b44243c                 mov      eax, dword ptr [esp + 0x3c]
0056CEAA 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056CEAE 8d542424                 lea      edx, [esp + 0x24]
0056CEB2 52                       push     edx
0056CEB3 50                       push     eax
0056CEB4 57                       push     edi
0056CEB5 e8d6fcffff               call     0x56cb90
0056CEBA 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0056CEBE 03c8                     add      ecx, eax
0056CEC0 894c2418                 mov      dword ptr [esp + 0x18], ecx
0056CEC4 8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
0056CEC8 8d3c8f                   lea      edi, [edi + ecx*4]
0056CECB e9bc000000               jmp      0x56cf8c
0056CED0 8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
0056CED4 81e1ffff0000             and      ecx, 0xffff
0056CEDA 3bd9                     cmp      ebx, ecx
0056CEDC 0f84a7000000             je       0x56cf89
0056CEE2 3b1d8cdeab00             cmp      ebx, dword ptr [0xabde8c]
0056CEE8 0f849b000000             je       0x56cf89
0056CEEE 33d2                     xor      edx, edx
0056CEF0 33c0                     xor      eax, eax
0056CEF2 8a5601                   mov      dl, byte ptr [esi + 1]
0056CEF5 8a4701                   mov      al, byte ptr [edi + 1]
0056CEF8 2bc2                     sub      eax, edx
0056CEFA 99                       cdq      
0056CEFB 33c2                     xor      eax, edx
0056CEFD 2bc2                     sub      eax, edx
0056CEFF 83f802                   cmp      eax, 2
0056CF02 7c08                     jl       0x56cf0c
0056CF04 8a442413                 mov      al, byte ptr [esp + 0x13]
0056CF08 84c0                     test     al, al
0056CF0A 747d                     je       0x56cf89
0056CF0C 8beb                     mov      ebp, ebx
0056CF0E 8bc3                     mov      eax, ebx
0056CF10 c1e510                   shl      ebp, 0x10
0056CF13 83e00f                   and      eax, 0xf
0056CF16 0be9                     or       ebp, ecx
0056CF18 c1e004                   shl      eax, 4
0056CF1B 83e10f                   and      ecx, 0xf
0056CF1E 0bc1                     or       eax, ecx
0056CF20 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056CF24 8b5114                   mov      edx, dword ptr [ecx + 0x14]
0056CF27 8d0440                   lea      eax, [eax + eax*2]
0056CF2A 8b0a                     mov      ecx, dword ptr [edx]
0056CF2C 8b54c110                 mov      edx, dword ptr [ecx + eax*8 + 0x10]
0056CF30 8d34c1                   lea      esi, [ecx + eax*8]
0056CF33 8d42ff                   lea      eax, [edx - 1]
0056CF36 85c0                     test     eax, eax
0056CF38 8b4e04                   mov      ecx, dword ptr [esi + 4]
0056CF3B 7c0a                     jl       0x56cf47
0056CF3D 3b29                     cmp      ebp, dword ptr [ecx]
0056CF3F 7442                     je       0x56cf83
0056CF41 83c108                   add      ecx, 8
0056CF44 48                       dec      eax
0056CF45 79f6                     jns      0x56cf3d
0056CF47 8b4e08                   mov      ecx, dword ptr [esi + 8]
0056CF4A 3bd1                     cmp      edx, ecx
0056CF4C 7c22                     jl       0x56cf70
0056CF4E 8a460d                   mov      al, byte ptr [esi + 0xd]
0056CF51 84c0                     test     al, al
0056CF53 7504                     jne      0x56cf59
0056CF55 85c9                     test     ecx, ecx
0056CF57 752a                     jne      0x56cf83
0056CF59 8b4614                   mov      eax, dword ptr [esi + 0x14]
0056CF5C 85c0                     test     eax, eax
0056CF5E 7e23                     jle      0x56cf83
0056CF60 8b16                     mov      edx, dword ptr [esi]
0056CF62 03c1                     add      eax, ecx
0056CF64 6a00                     push     0
0056CF66 50                       push     eax
0056CF67 8bce                     mov      ecx, esi
0056CF69 ff5208                   call     dword ptr [edx + 8]
0056CF6C 84c0                     test     al, al
0056CF6E 7413                     je       0x56cf83
0056CF70 8b4610                   mov      eax, dword ptr [esi + 0x10]
0056CF73 8b5604                   mov      edx, dword ptr [esi + 4]
0056CF76 8d4801                   lea      ecx, [eax + 1]
0056CF79 894e10                   mov      dword ptr [esi + 0x10], ecx
0056CF7C 892cc2                   mov      dword ptr [edx + eax*8], ebp
0056CF7F 896cc204                 mov      dword ptr [edx + eax*8 + 4], ebp
0056CF83 891d8cdeab00             mov      dword ptr [0xabde8c], ebx
0056CF89 83c704                   add      edi, 4
0056CF8C 3b7c2440                 cmp      edi, dword ptr [esp + 0x40]
0056CF90 0f86b5feffff             jbe      0x56ce4b
0056CF96 8b6c2430                 mov      ebp, dword ptr [esp + 0x30]
0056CF9A 8b74242c                 mov      esi, dword ptr [esp + 0x2c]
0056CF9E 3bee                     cmp      ebp, esi
0056CFA0 0f8746010000             ja       0x56d0ec
0056CFA6 8d46fc                   lea      eax, [esi - 4]
0056CFA9 33db                     xor      ebx, ebx
0056CFAB 668b5d02                 mov      bx, word ptr [ebp + 2]
0056CFAF 3be8                     cmp      ebp, eax
0056CFB1 8bc5                     mov      eax, ebp
0056CFB3 7309                     jae      0x56cfbe
0056CFB5 2b442438                 sub      eax, dword ptr [esp + 0x38]
0056CFB9 83c004                   add      eax, 4
0056CFBC eb0c                     jmp      0x56cfca
0056CFBE 8b4c2438                 mov      ecx, dword ptr [esp + 0x38]
0056CFC2 7404                     je       0x56cfc8
0056CFC4 8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
0056CFC8 2bc1                     sub      eax, ecx
0056CFCA 85db                     test     ebx, ebx
0056CFCC 7556                     jne      0x56d024
0056CFCE 8b542420                 mov      edx, dword ptr [esp + 0x20]
0056CFD2 33c9                     xor      ecx, ecx
0056CFD4 8a4d00                   mov      cl, byte ptr [ebp]
0056CFD7 3bca                     cmp      ecx, edx
0056CFD9 7541                     jne      0x56d01c
0056CFDB 33d2                     xor      edx, edx
0056CFDD 8a5001                   mov      dl, byte ptr [eax + 1]
0056CFE0 33c0                     xor      eax, eax
0056CFE2 8a4501                   mov      al, byte ptr [ebp + 1]
0056CFE5 2bc2                     sub      eax, edx
0056CFE7 99                       cdq      
0056CFE8 33c2                     xor      eax, edx
0056CFEA 2bc2                     sub      eax, edx
0056CFEC 83f802                   cmp      eax, 2
0056CFEF 7d2b                     jge      0x56d01c
0056CFF1 8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
0056CFF5 8d442428                 lea      eax, [esp + 0x28]
0056CFF9 50                       push     eax
0056CFFA 51                       push     ecx
0056CFFB 8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
0056CFFF 55                       push     ebp
0056D000 e88bfbffff               call     0x56cb90
0056D005 8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
0056D009 8b542428                 mov      edx, dword ptr [esp + 0x28]
0056D00D 03c8                     add      ecx, eax
0056D00F 894c2418                 mov      dword ptr [esp + 0x18], ecx
0056D013 8d6c9500                 lea      ebp, [ebp + edx*4]
0056D017 e9c8000000               jmp      0x56d0e4
0056D01C 83c504                   add      ebp, 4
0056D01F e9c0000000               jmp      0x56d0e4
0056D024 8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
0056D028 81e1ffff0000             and      ecx, 0xffff
0056D02E 3bd9                     cmp      ebx, ecx
0056D030 0f84a7000000             je       0x56d0dd
0056D036 3b1d8cdeab00             cmp      ebx, dword ptr [0xabde8c]
0056D03C 0f849b000000             je       0x56d0dd
0056D042 33d2                     xor      edx, edx
0056D044 8a5001                   mov      dl, byte ptr [eax + 1]
0056D047 33c0                     xor      eax, eax
0056D049 8a4501                   mov      al, byte ptr [ebp + 1]
0056D04C 2bc2                     sub      eax, edx
0056D04E 99                       cdq      
0056D04F 33c2                     xor      eax, edx
0056D051 2bc2                     sub      eax, edx
0056D053 83f802                   cmp      eax, 2
0056D056 7c08                     jl       0x56d060
0056D058 8a442413                 mov      al, byte ptr [esp + 0x13]
0056D05C 84c0                     test     al, al
0056D05E 747d                     je       0x56d0dd
0056D060 8bfb                     mov      edi, ebx
0056D062 8bc3                     mov      eax, ebx
0056D064 c1e710                   shl      edi, 0x10
0056D067 83e00f                   and      eax, 0xf
0056D06A 0bf9                     or       edi, ecx
0056D06C c1e004                   shl      eax, 4
0056D06F 83e10f                   and      ecx, 0xf
0056D072 0bc1                     or       eax, ecx
0056D074 8b4c2414                 mov      ecx, dword ptr [esp + 0x14]
0056D078 8b5114                   mov      edx, dword ptr [ecx + 0x14]
0056D07B 8d0440                   lea      eax, [eax + eax*2]
0056D07E 8b0a                     mov      ecx, dword ptr [edx]
0056D080 8b54c110                 mov      edx, dword ptr [ecx + eax*8 + 0x10]
0056D084 8d34c1                   lea      esi, [ecx + eax*8]
0056D087 8d42ff                   lea      eax, [edx - 1]
0056D08A 85c0                     test     eax, eax
0056D08C 8b4e04                   mov      ecx, dword ptr [esi + 4]
0056D08F 7c0a                     jl       0x56d09b
0056D091 3b39                     cmp      edi, dword ptr [ecx]
0056D093 7442                     je       0x56d0d7
0056D095 83c108                   add      ecx, 8
0056D098 48                       dec      eax
0056D099 79f6                     jns      0x56d091
0056D09B 8b4e08                   mov      ecx, dword ptr [esi + 8]
0056D09E 3bd1                     cmp      edx, ecx
0056D0A0 7c22                     jl       0x56d0c4
0056D0A2 8a460d                   mov      al, byte ptr [esi + 0xd]
0056D0A5 84c0                     test     al, al
0056D0A7 7504                     jne      0x56d0ad
0056D0A9 85c9                     test     ecx, ecx
0056D0AB 752a                     jne      0x56d0d7
0056D0AD 8b4614                   mov      eax, dword ptr [esi + 0x14]
0056D0B0 85c0                     test     eax, eax
0056D0B2 7e23                     jle      0x56d0d7
0056D0B4 8b16                     mov      edx, dword ptr [esi]
0056D0B6 03c1                     add      eax, ecx
0056D0B8 6a00                     push     0
0056D0BA 50                       push     eax
0056D0BB 8bce                     mov      ecx, esi
0056D0BD ff5208                   call     dword ptr [edx + 8]
0056D0C0 84c0                     test     al, al
0056D0C2 7413                     je       0x56d0d7
0056D0C4 8b4610                   mov      eax, dword ptr [esi + 0x10]
0056D0C7 8b5604                   mov      edx, dword ptr [esi + 4]
0056D0CA 8d4801                   lea      ecx, [eax + 1]
0056D0CD 894e10                   mov      dword ptr [esi + 0x10], ecx
0056D0D0 893cc2                   mov      dword ptr [edx + eax*8], edi
0056D0D3 897cc204                 mov      dword ptr [edx + eax*8 + 4], edi
0056D0D7 891d8cdeab00             mov      dword ptr [0xabde8c], ebx
0056D0DD 8b74242c                 mov      esi, dword ptr [esp + 0x2c]
0056D0E1 83c504                   add      ebp, 4
0056D0E4 3bee                     cmp      ebp, esi
0056D0E6 0f86bafeffff             jbe      0x56cfa6
0056D0EC 8b442418                 mov      eax, dword ptr [esp + 0x18]
0056D0F0 5f                       pop      edi
0056D0F1 5e                       pop      esi
0056D0F2 5d                       pop      ebp
0056D0F3 5b                       pop      ebx
0056D0F4 83c424                   add      esp, 0x24
0056D0F7 c20c00                   ret      0xc
0056D0FA 90                       nop      
0056D0FB 90                       nop      
0056D0FC 90                       nop      
0056D0FD 90                       nop      
0056D0FE 90                       nop      
0056D0FF 90                       nop      
0056D100 51                       push     ecx
0056D101 8b442410                 mov      eax, dword ptr [esp + 0x10]
0056D105 53                       push     ebx
0056D106 55                       push     ebp
0056D107 56                       push     esi
0056D108 83f8ff                   cmp      eax, -1
0056D10B 57                       push     edi
0056D10C 894c2410                 mov      dword ptr [esp + 0x10], ecx
0056D110 750a                     jne      0x56d11c
0056D112 5f                       pop      edi
0056D113 5e                       pop      esi
0056D114 5d                       pop      ebp
0056D115 b001                     mov      al, 1
0056D117 5b                       pop      ebx
0056D118 59                       pop      ecx
0056D119 c21800                   ret      0x18
0056D11C 8b5c2418                 mov      ebx, dword ptr [esp + 0x18]
0056D120 6a01                     push     1
0056D122 53                       push     ebx
0056D123 b9e8f78700               mov      ecx, 0x87f7e8
0056D128 e833b30000               call     0x578460
0056D12D 0fbf0b                   movsx    ecx, word ptr [ebx]
0056D130 8b35dcf88700             mov      esi, dword ptr [0x87f8dc]
0056D136 88442418                 mov      byte ptr [esp + 0x18], al
0056D13A 0fbf4302                 movsx    eax, word ptr [ebx + 2]
0056D13E 8d1408                   lea      edx, [eax + ecx]
0056D141 3bd6                     cmp      edx, esi
0056D143 7e1e                     jle      0x56d163
0056D145 8bf9                     mov      edi, ecx
0056D147 2bf8                     sub      edi, eax
0056D149 3bfe                     cmp      edi, esi
0056D14B 7d16                     jge      0x56d163
0056D14D 2bc1                     sub      eax, ecx
0056D14F 3bc6                     cmp      eax, esi
0056D151 7d10                     jge      0x56d163
0056D153 a1e0f88700               mov      eax, dword ptr [0x87f8e0]
0056D158 8d0c46                   lea      ecx, [esi + eax*2]
0056D15B 3bd1                     cmp      edx, ecx
0056D15D 7f04                     jg       0x56d163
0056D15F b001                     mov      al, 1
0056D161 eb02                     jmp      0x56d165
0056D163 32c0                     xor      al, al
0056D165 8a4c2418                 mov      cl, byte ptr [esp + 0x18]
0056D169 84c9                     test     cl, cl
0056D16B 750e                     jne      0x56d17b
0056D16D 84c0                     test     al, al
0056D16F 740a                     je       0x56d17b
0056D171 5f                       pop      edi
0056D172 5e                       pop      esi
0056D173 5d                       pop      ebp
0056D174 b001                     mov      al, 1
0056D176 5b                       pop      ebx
0056D177 59                       pop      ecx
0056D178 c21800                   ret      0x18
0056D17B 8b74241c                 mov      esi, dword ptr [esp + 0x1c]
0056D17F 6a01                     push     1
0056D181 56                       push     esi
0056D182 b9e8f78700               mov      ecx, 0x87f7e8
0056D187 e8d4b20000               call     0x578460
0056D18C 0fbf16                   movsx    edx, word ptr [esi]
0056D18F 0fbf4e02                 movsx    ecx, word ptr [esi + 2]
0056D193 8b3ddcf88700             mov      edi, dword ptr [0x87f8dc]
0056D199 8844241c                 mov      byte ptr [esp + 0x1c], al
0056D19D 8d2c11                   lea      ebp, [ecx + edx]
0056D1A0 3bef                     cmp      ebp, edi
0056D1A2 7e1f                     jle      0x56d1c3
0056D1A4 8bc2                     mov      eax, edx
0056D1A6 2bc1                     sub      eax, ecx
0056D1A8 3bc7                     cmp      eax, edi
0056D1AA 7d17                     jge      0x56d1c3
0056D1AC 2bca                     sub      ecx, edx
0056D1AE 3bcf                     cmp      ecx, edi
0056D1B0 7d11                     jge      0x56d1c3
0056D1B2 8b0de0f88700             mov      ecx, dword ptr [0x87f8e0]
0056D1B8 8d144f                   lea      edx, [edi + ecx*2]
0056D1BB 3bea                     cmp      ebp, edx
0056D1BD 7f04                     jg       0x56d1c3
0056D1BF b001                     mov      al, 1
0056D1C1 eb02                     jmp      0x56d1c5
0056D1C3 32c0                     xor      al, al
0056D1C5 8a4c242c                 mov      cl, byte ptr [esp + 0x2c]
0056D1C9 84c9                     test     cl, cl
0056D1CB 741e                     je       0x56d1eb
0056D1CD 8a4c2418                 mov      cl, byte ptr [esp + 0x18]
0056D1D1 84c9                     test     cl, cl
0056D1D3 7416                     je       0x56d1eb
0056D1D5 8a4c241c                 mov      cl, byte ptr [esp + 0x1c]
0056D1D9 84c9                     test     cl, cl
0056D1DB 750e                     jne      0x56d1eb
0056D1DD 84c0                     test     al, al
0056D1DF 740a                     je       0x56d1eb
0056D1E1 5f                       pop      edi
0056D1E2 5e                       pop      esi
0056D1E3 5d                       pop      ebp
0056D1E4 b001                     mov      al, 1
0056D1E6 5b                       pop      ebx
0056D1E7 59                       pop      ecx
0056D1E8 c21800                   ret      0x18
0056D1EB 8b442428                 mov      eax, dword ptr [esp + 0x28]
0056D1EF 8b7c2420                 mov      edi, dword ptr [esp + 0x20]
0056D1F3 50                       push     eax
0056D1F4 57                       push     edi
0056D1F5 56                       push     esi
0056D1F6 8b74241c                 mov      esi, dword ptr [esp + 0x1c]
0056D1FA 8bce                     mov      ecx, esi
0056D1FC e82f000000               call     0x56d230
0056D201 8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
0056D205 8be8                     mov      ebp, eax
0056D207 51                       push     ecx
0056D208 57                       push     edi
0056D209 53                       push     ebx
0056D20A 8bce                     mov      ecx, esi
0056D20C e81f000000               call     0x56d230
0056D211 33d2                     xor      edx, edx
0056D213 3bc5                     cmp      eax, ebp
0056D215 5f                       pop      edi
0056D216 5e                       pop      esi
0056D217 0f94c2                   sete     dl
0056D21A 5d                       pop      ebp
0056D21B 8ac2                     mov      al, dl
0056D21D 5b                       pop      ebx
0056D21E 59                       pop      ecx
0056D21F c21800                   ret      0x18
0056D222 90                       nop      
0056D223 90                       nop      
0056D224 90                       nop      
0056D225 90                       nop      
0056D226 90                       nop      
0056D227 90                       nop      
0056D228 90                       nop      
0056D229 90                       nop      
0056D22A 90                       nop      
0056D22B 90                       nop      
0056D22C 90                       nop      
0056D22D 90                       nop      
0056D22E 90                       nop      
0056D22F 90                       nop      
