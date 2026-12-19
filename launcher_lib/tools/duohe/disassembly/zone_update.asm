0056C510 sub      esp, 0x54
0056C513 push     ebx
0056C514 push     ebp
0056C515 mov      ebp, ecx
0056C517 or       eax, 0xffffffff
0056C51A mov      dword ptr [esp + 0x14], eax
0056C51E mov      dword ptr [esp + 0x34], eax
0056C522 mov      eax, dword ptr [ebp + 0x6c]
0056C525 mov      ecx, dword ptr [ebp + 0x68]
0056C528 push     esi
0056C529 mov      esi, dword ptr [ebp + 0x14]
0056C52C xor      ebx, ebx
0056C52E lea      edx, [ecx + eax*4]
0056C531 mov      dword ptr [esp + 0x4c], ebx
0056C535 mov      dword ptr [esp + 0x50], ebx
0056C539 mov      byte ptr [esp + 0x54], 1
0056C53E mov      byte ptr [esp + 0x55], bl
0056C542 mov      dword ptr [esp + 0x48], 0x7ed580
0056C54A mov      dword ptr [esp + 0x58], ebx
0056C54E mov      dword ptr [esp + 0x5c], 0x12c
0056C556 mov      eax, dword ptr [esi + 8]
0056C559 cmp      eax, ebx
0056C55B push     edi
0056C55C mov      dword ptr [esp + 0x48], ebp
0056C560 mov      dword ptr [esp + 0x2c], edx
0056C564 jle      0x56c57e
0056C566 xor      edi, edi
0056C568 mov      eax, dword ptr [esi]
0056C56A mov      edx, dword ptr [eax + edi]
0056C56D lea      ecx, [eax + edi]
0056C570 call     dword ptr [edx + 0xc]
0056C573 mov      eax, dword ptr [esi + 8]
0056C576 inc      ebx
0056C577 add      edi, 0x18
0056C57A cmp      ebx, eax
0056C57C jl       0x56c568
0056C57E lea      esi, [ebp + 0x18]
0056C581 mov      edi, 0xd
0056C586 mov      eax, dword ptr [esi]
0056C588 test     eax, eax
0056C58A je       0x56c59b
0056C58C push     eax
0056C58D call     0x7c8b3d
0056C592 add      esp, 4
0056C595 mov      dword ptr [esi], 0
0056C59B add      esi, 4
0056C59E dec      edi
0056C59F jne      0x56c586
0056C5A1 mov      eax, dword ptr [ebp + 0x68]
0056C5A4 mov      ebx, dword ptr [esp + 0x2c]
0056C5A8 cmp      eax, ebx
0056C5AA jae      0x56c5b9
0056C5AC mov      word ptr [eax + 2], 0
0056C5B2 add      eax, 4
0056C5B5 cmp      eax, ebx
0056C5B7 jb       0x56c5ac
0056C5B9 mov      eax, dword ptr [esp + 0x54]
0056C5BD mov      ecx, dword ptr [esp + 0x5c]
0056C5C1 cmp      ecx, eax
0056C5C3 mov      edi, 1
0056C5C8 jl       0x56c5f2
0056C5CA mov      cl, byte ptr [esp + 0x59]
0056C5CE test     cl, cl
0056C5D0 jne      0x56c5d6
0056C5D2 test     eax, eax
0056C5D4 jne      0x56c608
0056C5D6 mov      ecx, dword ptr [esp + 0x60]
0056C5DA test     ecx, ecx
0056C5DC jle      0x56c608
0056C5DE add      eax, ecx
0056C5E0 push     0
0056C5E2 push     eax
0056C5E3 mov      eax, dword ptr [esp + 0x54]
0056C5E7 lea      ecx, [esp + 0x54]
0056C5EB call     dword ptr [eax + 8]
0056C5EE test     al, al
0056C5F0 je       0x56c608
0056C5F2 mov      ecx, dword ptr [esp + 0x5c]
0056C5F6 mov      eax, ecx
0056C5F8 inc      ecx
0056C5F9 mov      dword ptr [esp + 0x5c], ecx
0056C5FD mov      ecx, dword ptr [esp + 0x50]
0056C601 mov      dword ptr [ecx + eax*4], 7
0056C608 mov      esi, dword ptr [ebp + 0x68]
0056C60B mov      dword ptr [esp + 0x30], 0
0056C613 cmp      esi, ebx
0056C615 jae      0x56c6c2
0056C61B mov      ebx, dword ptr [esp + 0x3c]
0056C61F xor      eax, eax
0056C621 mov      al, byte ptr [esi]
0056C623 cmp      eax, 7
0056C626 mov      dword ptr [esp + 0x3c], eax
0056C62A je       0x56c6b5
0056C630 cmp      word ptr [esi + 2], 0
0056C635 jne      0x56c6b5
0056C637 lea      edx, [esp + 0x30]
0056C63B mov      ecx, ebp
0056C63D push     edx
0056C63E push     edi
0056C63F push     esi
0056C640 mov      dword ptr [0xabde8c], 0
0056C64A call     0x56cb90
0056C64F cmp      eax, ebx
0056C651 jle      0x56c661
0056C653 mov      ecx, edi
0056C655 mov      ebx, eax
0056C657 and      ecx, 0xffff
0056C65D mov      dword ptr [esp + 0x1c], ecx
0056C661 mov      eax, dword ptr [esp + 0x54]
0056C665 mov      ecx, dword ptr [esp + 0x5c]
0056C669 cmp      ecx, eax
0056C66B jl       0x56c695
0056C66D mov      cl, byte ptr [esp + 0x59]
0056C671 test     cl, cl
0056C673 jne      0x56c679
0056C675 test     eax, eax
0056C677 jne      0x56c6ab
0056C679 mov      ecx, dword ptr [esp + 0x60]
0056C67D test     ecx, ecx
0056C67F jle      0x56c6ab
0056C681 add      eax, ecx
0056C683 push     0
0056C685 push     eax
0056C686 mov      eax, dword ptr [esp + 0x54]
0056C68A lea      ecx, [esp + 0x54]
0056C68E call     dword ptr [eax + 8]
0056C691 test     al, al
0056C693 je       0x56c6ab
0056C695 mov      ecx, dword ptr [esp + 0x5c]
0056C699 mov      edx, dword ptr [esp + 0x3c]
0056C69D mov      eax, ecx
0056C69F inc      ecx
0056C6A0 mov      dword ptr [esp + 0x5c], ecx
0056C6A4 mov      ecx, dword ptr [esp + 0x50]
0056C6A8 mov      dword ptr [ecx + eax*4], edx
0056C6AB mov      eax, dword ptr [esp + 0x30]
0056C6AF inc      edi
0056C6B0 lea      esi, [esi + eax*4]
0056C6B3 jmp      0x56c6b8
0056C6B5 add      esi, 4
0056C6B8 cmp      esi, dword ptr [esp + 0x2c]
0056C6BC jb       0x56c61f
0056C6C2 and      edi, 0xffff
0056C6C8 mov      dword ptr [ebp + 0x4c], edi
0056C6CB mov      eax, dword ptr [ebp + 0x60]
0056C6CE dec      eax
0056C6CF js       0x56c7e6
0056C6D5 mov      ecx, eax
0056C6D7 shl      ecx, 4
0056C6DA inc      eax
0056C6DB mov      dword ptr [esp + 0x2c], ecx
0056C6DF mov      dword ptr [esp + 0x28], eax
0056C6E3 mov      edx, dword ptr [ebp + 0x54]
0056C6E6 mov      al, byte ptr [edx + ecx + 8]
0056C6EA lea      esi, [edx + ecx]
0056C6ED test     al, al
0056C6EF je       0x56c7cc
0056C6F5 mov      eax, dword ptr [ebp + 0xf8]
0056C6FB mov      ecx, dword ptr [ebp + 0xf4]
0056C701 movsx    edx, word ptr [esi]
0056C704 lea      edi, [eax + ecx + 1]
0056C708 movsx    ecx, word ptr [esi + 2]
0056C70C imul     ecx, edi
0056C70F add      ecx, edx
0056C711 jns      0x56c717
0056C713 xor      ecx, ecx
0056C715 jmp      0x56c721
0056C717 mov      eax, dword ptr [ebp + 0x6c]
0056C71A cmp      ecx, eax
0056C71C jl       0x56c721
0056C71E lea      ecx, [eax - 1]
0056C721 movsx    edx, word ptr [esi + 6]
0056C725 mov      ebx, dword ptr [ebp + 0x68]
0056C728 imul     edx, edi
0056C72B xor      eax, eax
0056C72D mov      ax, word ptr [ebx + ecx*4 + 2]
0056C732 movsx    ecx, word ptr [esi + 4]
0056C736 add      edx, ecx
0056C738 jns      0x56c73e
0056C73A xor      edx, edx
0056C73C jmp      0x56c748
0056C73E mov      ecx, dword ptr [ebp + 0x6c]
0056C741 cmp      edx, ecx
0056C743 jl       0x56c748
0056C745 lea      edx, [ecx - 1]
0056C748 xor      ecx, ecx
0056C74A mov      cx, word ptr [ebx + edx*4 + 2]
0056C74F cmp      ecx, eax
0056C751 je       0x56c7cc
0056C753 jge      0x56c75b
0056C755 mov      edx, ecx
0056C757 mov      ecx, eax
0056C759 mov      eax, edx
0056C75B mov      ebx, eax
0056C75D and      eax, 0xf
0056C760 shl      ebx, 0x10
0056C763 or       ebx, ecx
0056C765 and      ecx, 0xf
0056C768 shl      eax, 4
0056C76B or       eax, ecx
0056C76D lea      edx, [eax + eax*2]
0056C770 mov      eax, dword ptr [ebp + 0x14]
0056C773 mov      ecx, dword ptr [eax]
0056C775 lea      esi, [ecx + edx*8]
0056C778 mov      edx, dword ptr [ecx + edx*8 + 0x10]
0056C77C mov      ecx, dword ptr [esi + 4]
0056C77F lea      eax, [edx - 1]
0056C782 test     eax, eax
0056C784 jl       0x56c790
0056C786 cmp      ebx, dword ptr [ecx]
0056C788 je       0x56c7cc
0056C78A add      ecx, 8
0056C78D dec      eax
0056C78E jns      0x56c786
0056C790 mov      ecx, dword ptr [esi + 8]
0056C793 cmp      edx, ecx
0056C795 jl       0x56c7b9
0056C797 mov      al, byte ptr [esi + 0xd]
0056C79A test     al, al
0056C79C jne      0x56c7a2
0056C79E test     ecx, ecx
0056C7A0 jne      0x56c7cc
0056C7A2 mov      eax, dword ptr [esi + 0x14]
0056C7A5 test     eax, eax
0056C7A7 jle      0x56c7cc
0056C7A9 mov      edx, dword ptr [esi]
0056C7AB add      eax, ecx
0056C7AD push     0
0056C7AF push     eax
0056C7B0 mov      ecx, esi
0056C7B2 call     dword ptr [edx + 8]
0056C7B5 test     al, al
0056C7B7 je       0x56c7cc
0056C7B9 mov      eax, dword ptr [esi + 0x10]
0056C7BC mov      edx, dword ptr [esi + 4]
0056C7BF lea      ecx, [eax + 1]
0056C7C2 mov      dword ptr [esi + 0x10], ecx
0056C7C5 mov      dword ptr [edx + eax*8], ebx
0056C7C8 mov      dword ptr [edx + eax*8 + 4], ebx
0056C7CC mov      ecx, dword ptr [esp + 0x2c]
0056C7D0 mov      eax, dword ptr [esp + 0x28]
0056C7D4 sub      ecx, 0x10
0056C7D7 dec      eax
0056C7D8 mov      dword ptr [esp + 0x2c], ecx
0056C7DC mov      dword ptr [esp + 0x28], eax
0056C7E0 jne      0x56c6e3
0056C7E6 mov      eax, dword ptr [ebp + 0x4c]
0056C7E9 shl      eax, 1
0056C7EB push     eax
0056C7EC call     0x7c8e17
0056C7F1 mov      ecx, dword ptr [ebp + 0x4c]
0056C7F4 mov      ebx, eax
0056C7F6 add      esp, 4
0056C7F9 xor      eax, eax
0056C7FB test     ecx, ecx