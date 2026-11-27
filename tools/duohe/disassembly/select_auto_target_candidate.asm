# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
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
006F90A0  84c9                     test     cl, cl
006F90A2  743a                     je       0x6f90de
006F90A4  8b06                     mov      eax, dword ptr [esi]
006F90A6  8bce                     mov      ecx, esi
006F90A8  ff9084000000             call     dword ptr [eax + 0x84]
006F90AE  8a88970d0000             mov      cl, byte ptr [eax + 0xd97]
006F90B4  84c9                     test     cl, cl
006F90B6  7426                     je       0x6f90de
006F90B8  8b16                     mov      edx, dword ptr [esi]
006F90BA  8bce                     mov      ecx, esi
006F90BC  ff9284000000             call     dword ptr [edx + 0x84]
006F90C2  8a88140d0000             mov      cl, byte ptr [eax + 0xd14]
006F90C8  84c9                     test     cl, cl
006F90CA  7412                     je       0x6f90de
006F90CC  8b06                     mov      eax, dword ptr [esi]
006F90CE  8bce                     mov      ecx, esi
006F90D0  ff9084000000             call     dword ptr [eax + 0x84]
006F90D6  8b80b8050000             mov      eax, dword ptr [eax + 0x5b8]
006F90DC  eb38                     jmp      0x6f9116
006F90DE  8b16                     mov      edx, dword ptr [esi]
006F90E0  6a01                     push     1
006F90E2  8bce                     mov      ecx, esi
006F90E4  ff9268010000             call     dword ptr [edx + 0x168]
006F90EA  8bf8                     mov      edi, eax
006F90EC  8b06                     mov      eax, dword ptr [esi]
006F90EE  6a00                     push     0
006F90F0  8bce                     mov      ecx, esi
006F90F2  ff9068010000             call     dword ptr [eax + 0x168]
006F90F8  3bc7                     cmp      eax, edi
006F90FA  7e0e                     jle      0x6f910a
006F90FC  8b16                     mov      edx, dword ptr [esi]
006F90FE  6a00                     push     0
006F9100  8bce                     mov      ecx, esi
006F9102  ff9268010000             call     dword ptr [edx + 0x168]
006F9108  eb0c                     jmp      0x6f9116
006F910A  8b06                     mov      eax, dword ptr [esi]
006F910C  6a01                     push     1
006F910E  8bce                     mov      ecx, esi
006F9110  ff9068010000             call     dword ptr [eax + 0x168]
006F9116  99                       cdq      
006F9117  81e2ff000000             and      edx, 0xff
006F911D  8bce                     mov      ecx, esi
006F911F  03c2                     add      eax, edx
006F9121  8b16                     mov      edx, dword ptr [esi]
006F9123  8bf8                     mov      edi, eax
006F9125  c1ff08                   sar      edi, 8
006F9128  ff9284000000             call     dword ptr [edx + 0x84]
006F912E  8b808c060000             mov      eax, dword ptr [eax + 0x68c]
006F9134  99                       cdq      
006F9135  81e2ff000000             and      edx, 0xff
006F913B  03c2                     add      eax, edx
006F913D  c1f808                   sar      eax, 8
006F9140  8d440701                 lea      eax, [edi + eax + 1]
006F9144  89442438                 mov      dword ptr [esp + 0x38], eax
006F9148  8b4c2474                 mov      ecx, dword ptr [esp + 0x74]
006F914C  8b01                     mov      eax, dword ptr [ecx]
006F914E  99                       cdq      
006F914F  81e2ff000000             and      edx, 0xff
006F9155  03c2                     add      eax, edx
006F9157  c1f808                   sar      eax, 8
006F915A  6689442474               mov      word ptr [esp + 0x74], ax
006F915F  8b4104                   mov      eax, dword ptr [ecx + 4]
006F9162  99                       cdq      
006F9163  81e2ff000000             and      edx, 0xff
006F9169  03c2                     add      eax, edx
006F916B  8b16                     mov      edx, dword ptr [esi]
006F916D  c1f808                   sar      eax, 8
006F9170  6689442476               mov      word ptr [esp + 0x76], ax
006F9175  8b4c2474                 mov      ecx, dword ptr [esp + 0x74]
006F9179  894c2458                 mov      dword ptr [esp + 0x58], ecx
006F917D  8bce                     mov      ecx, esi
006F917F  ff9200040000             call     dword ptr [edx + 0x400]
006F9185  84c0                     test     al, al
006F9187  741e                     je       0x6f91a7
006F9189  8b06                     mov      eax, dword ptr [esi]
006F918B  8bce                     mov      ecx, esi
006F918D  ff9004040000             call     dword ptr [eax + 0x404]
006F9193  e9802d5300               jmp      0xc2bf18
006F9198  90                       nop      
006F9199  8b91480f0000             mov      edx, dword ptr [ecx + 0xf48]
006F919F  8d441001                 lea      eax, [eax + edx + 1]
006F91A3  89442438                 mov      dword ptr [esp + 0x38], eax
006F91A7  85db                     test     ebx, ebx
006F91A9  0f84dc010000             je       0x6f938b
006F91AF  8b4c2438                 mov      ecx, dword ptr [esp + 0x38]
006F91B3  8b5c2414                 mov      ebx, dword ptr [esp + 0x14]
006F91B7  8d542458                 lea      edx, [esp + 0x58]
006F91BB  51                       push     ecx
006F91BC  52                       push     edx
006F91BD  b9e8f78700               mov      ecx, 0x87f7e8
006F91C2  81cb02800000             or       ebx, 0x8002
006F91C8  e8d3c5e6ff               call     0x5657a0
006F91CD  50                       push     eax
006F91CE  b988788800               mov      ecx, 0x887888
006F91D3  e86899d1ff               call     0x412b40
006F91D8  b988788800               mov      ecx, 0x887888
006F91DD  e8bea5d1ff               call     0x4137a0
006F91E2  8be8                     mov      ebp, eax
006F91E4  85ed                     test     ebp, ebp
006F91E6  0f849f010000             je       0x6f938b
006F91EC  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F91F2  55                       push     ebp
006F91F3  c744247800000000         mov      dword ptr [esp + 0x78], 0
006F91FB  e89008e0ff               call     0x4f9a90
006F9200  84c0                     test     al, al
006F9202  742a                     je       0x6f922e
006F9204  8b06                     mov      eax, dword ptr [esi]
006F9206  8bce                     mov      ecx, esi
006F9208  ff9084000000             call     dword ptr [eax + 0x84]
006F920E  8a88c0060000             mov      cl, byte ptr [eax + 0x6c0]
006F9214  84c9                     test     cl, cl
006F9216  7516                     jne      0x6f922e
006F9218  8a8698020000             mov      al, byte ptr [esi + 0x298]
006F921E  84c0                     test     al, al
006F9220  750c                     jne      0x6f922e
006F9222  8a442413                 mov      al, byte ptr [esp + 0x13]
006F9226  84c0                     test     al, al
006F9228  0f8449010000             je       0x6f9377
006F922E  8b442470                 mov      eax, dword ptr [esp + 0x70]
006F9232  f6c440                   test     ah, 0x40
006F9235  741a                     je       0x6f9251
006F9237  8b8d1c020000             mov      ecx, dword ptr [ebp + 0x21c]
006F923D  51                       push     ecx
006F923E  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9244  e80708e0ff               call     0x4f9a50
006F9249  84c0                     test     al, al
006F924B  0f8426010000             je       0x6f9377
006F9251  8a4574                   mov      al, byte ptr [ebp + 0x74]
006F9254  84c0                     test     al, al
006F9256  0f841b010000             je       0x6f9377
006F925C  8b5500                   mov      edx, dword ptr [ebp]
006F925F  8bcd                     mov      ecx, ebp
006F9261  ff5278                   call     dword ptr [edx + 0x78]
006F9264  83f802                   cmp      eax, 2
006F9267  0f840a010000             je       0x6f9377
006F926D  8a442478                 mov      al, byte ptr [esp + 0x78]
006F9271  84c0                     test     al, al
006F9273  741d                     je       0x6f9292
006F9275  8b851c020000             mov      eax, dword ptr [ebp + 0x21c]
006F927B  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9281  8b5030                   mov      edx, dword ptr [eax + 0x30]
006F9284  8b8100560000             mov      eax, dword ptr [ecx + 0x5600]
006F928A  3bd0                     cmp      edx, eax
006F928C  0f85e5000000             jne      0x6f9377
006F9292  8b4c242c                 mov      ecx, dword ptr [esp + 0x2c]
006F9296  8b542470                 mov      edx, dword ptr [esp + 0x70]
006F929A  6890eab000               push     0xb0ea90
006F929F  8d442478                 lea      eax, [esp + 0x78]
006F92A3  6aff                     push     -1
006F92A5  50                       push     eax
006F92A6  55                       push     ebp
006F92A7  51                       push     ecx
006F92A8  53                       push     ebx
006F92A9  52                       push     edx
006F92AA  8bce                     mov      ecx, esi
006F92AC  e8efe9ffff               call     0x6f7ca0
006F92B1  84c0                     test     al, al
006F92B3  0f84be000000             je       0x6f9377
006F92B9  8b06                     mov      eax, dword ptr [esi]
006F92BB  8bce                     mov      ecx, esi
006F92BD  ff9084000000             call     dword ptr [eax + 0x84]
006F92C3  8a88b0060000             mov      cl, byte ptr [eax + 0x6b0]
006F92C9  84c9                     test     cl, cl
006F92CB  0f8492000000             je       0x6f9363
006F92D1  8b8e60040000             mov      ecx, dword ptr [esi + 0x460]
006F92D7  8b8668040000             mov      eax, dword ptr [esi + 0x468]
006F92DD  8dbe58040000             lea      edi, [esi + 0x458]
006F92E3  3bc1                     cmp      eax, ecx
006F92E5  7c22                     jl       0x6f9309
006F92E7  8a470d                   mov      al, byte ptr [edi + 0xd]
006F92EA  84c0                     test     al, al
006F92EC  7504                     jne      0x6f92f2
006F92EE  85c9                     test     ecx, ecx
006F92F0  7526                     jne      0x6f9318
006F92F2  8b4714                   mov      eax, dword ptr [edi + 0x14]
006F92F5  85c0                     test     eax, eax
006F92F7  7e1f                     jle      0x6f9318
006F92F9  8b17                     mov      edx, dword ptr [edi]
006F92FB  03c1                     add      eax, ecx
006F92FD  6a00                     push     0
006F92FF  50                       push     eax
006F9300  8bcf                     mov      ecx, edi
006F9302  ff5208                   call     dword ptr [edx + 8]
006F9305  84c0                     test     al, al
006F9307  740f                     je       0x6f9318
006F9309  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F930C  8b5704                   mov      edx, dword ptr [edi + 4]
006F930F  8d4801                   lea      ecx, [eax + 1]
006F9312  894f10                   mov      dword ptr [edi + 0x10], ecx
006F9315  892c82                   mov      dword ptr [edx + eax*4], ebp
006F9318  8b8e48040000             mov      ecx, dword ptr [esi + 0x448]
006F931E  8b8650040000             mov      eax, dword ptr [esi + 0x450]
006F9324  8dbe40040000             lea      edi, [esi + 0x440]
006F932A  3bc1                     cmp      eax, ecx
006F932C  7c22                     jl       0x6f9350
006F932E  8a470d                   mov      al, byte ptr [edi + 0xd]
006F9331  84c0                     test     al, al
006F9333  7504                     jne      0x6f9339
006F9335  85c9                     test     ecx, ecx
006F9337  752a                     jne      0x6f9363
006F9339  8b4714                   mov      eax, dword ptr [edi + 0x14]
006F933C  85c0                     test     eax, eax
006F933E  7e23                     jle      0x6f9363
006F9340  8b17                     mov      edx, dword ptr [edi]
006F9342  03c1                     add      eax, ecx
006F9344  6a00                     push     0
006F9346  50                       push     eax
006F9347  8bcf                     mov      ecx, edi
006F9349  ff5208                   call     dword ptr [edx + 8]
006F934C  84c0                     test     al, al
006F934E  7413                     je       0x6f9363
006F9350  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F9353  8b5704                   mov      edx, dword ptr [edi + 4]
006F9356  8d4801                   lea      ecx, [eax + 1]
006F9359  894f10                   mov      dword ptr [edi + 0x10], ecx
006F935C  8b4c2474                 mov      ecx, dword ptr [esp + 0x74]
006F9360  890c82                   mov      dword ptr [edx + eax*4], ecx
006F9363  8b442474                 mov      eax, dword ptr [esp + 0x74]
006F9367  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F936B  3bc1                     cmp      eax, ecx
006F936D  7e08                     jle      0x6f9377
006F936F  896c2420                 mov      dword ptr [esp + 0x20], ebp
006F9373  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F9377  b988788800               mov      ecx, 0x887888
006F937C  e81fa4d1ff               call     0x4137a0
006F9381  8be8                     mov      ebp, eax
006F9383  85ed                     test     ebp, ebp
006F9385  0f8561feffff             jne      0x6f91ec
006F938B  8b442470                 mov      eax, dword ptr [esp + 0x70]
006F938F  a810                     test     al, 0x10
006F9391  7405                     je       0x6f9398
006F9393  834c241404               or       dword ptr [esp + 0x14], 4
006F9398  83f005                   xor      eax, 5
006F939B  0f84000a0000             je       0x6f9da1
006F93A1  8b4c2438                 mov      ecx, dword ptr [esp + 0x38]
006F93A5  33c0                     xor      eax, eax
006F93A7  3bc8                     cmp      ecx, eax
006F93A9  6689442434               mov      word ptr [esp + 0x34], ax
006F93AE  6689442436               mov      word ptr [esp + 0x36], ax
006F93B3  89442430                 mov      dword ptr [esp + 0x30], eax
006F93B7  89442424                 mov      dword ptr [esp + 0x24], eax
006F93BB  0f8ee0090000             jle      0x6f9da1
006F93C1  8b442424                 mov      eax, dword ptr [esp + 0x24]
006F93C5  8bf8                     mov      edi, eax
006F93C7  f7df                     neg      edi
006F93C9  3bf8                     cmp      edi, eax
006F93CB  897c2440                 mov      dword ptr [esp + 0x40], edi
006F93CF  0f8f7c030000             jg       0x6f9751
006F93D5  f7d8                     neg      eax
006F93D7  6689442462               mov      word ptr [esp + 0x62], ax
006F93DC  eb04                     jmp      0x6f93e2
006F93DE  8b7c2440                 mov      edi, dword ptr [esp + 0x40]
006F93E2  8b44245a                 mov      eax, dword ptr [esp + 0x5a]
006F93E6  8b4c2462                 mov      ecx, dword ptr [esp + 0x62]
006F93EA  8b542458                 mov      edx, dword ptr [esp + 0x58]
006F93EE  03c1                     add      eax, ecx
006F93F0  03d7                     add      edx, edi
006F93F2  6689442446               mov      word ptr [esp + 0x46], ax
006F93F7  6689542444               mov      word ptr [esp + 0x44], dx
006F93FC  8b542444                 mov      edx, dword ptr [esp + 0x44]
006F9400  8d442428                 lea      eax, [esp + 0x28]
006F9404  b9e8f78700               mov      ecx, 0x87f7e8
006F9409  50                       push     eax
006F940A  8954242c                 mov      dword ptr [esp + 0x2c], edx
006F940E  e8edeee6ff               call     0x568300
006F9413  84c0                     test     al, al
006F9415  0f84f3060000             je       0x6f9b0e
006F941B  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
006F941F  8b5c2470                 mov      ebx, dword ptr [esp + 0x70]
006F9423  8d542418                 lea      edx, [esp + 0x18]
006F9427  51                       push     ecx
006F9428  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F942C  8d442478                 lea      eax, [esp + 0x78]
006F9430  52                       push     edx
006F9431  50                       push     eax
006F9432  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F9436  8d542434                 lea      edx, [esp + 0x34]
006F943A  51                       push     ecx
006F943B  52                       push     edx
006F943C  50                       push     eax
006F943D  53                       push     ebx
006F943E  8bce                     mov      ecx, esi
006F9440  e81bf5ffff               call     0x6f8960
006F9445  84c0                     test     al, al
006F9447  0f8416010000             je       0x6f9563
006F944D  8b442474                 mov      eax, dword ptr [esp + 0x74]
006F9451  85c0                     test     eax, eax
006F9453  0f840a010000             je       0x6f9563
006F9459  8a4c2478                 mov      cl, byte ptr [esp + 0x78]
006F945D  84c9                     test     cl, cl
006F945F  741d                     je       0x6f947e
006F9461  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9467  8b901c020000             mov      edx, dword ptr [eax + 0x21c]
006F946D  8b5230                   mov      edx, dword ptr [edx + 0x30]
006F9470  8bb900560000             mov      edi, dword ptr [ecx + 0x5600]
006F9476  3bd7                     cmp      edx, edi
006F9478  0f85e5000000             jne      0x6f9563
006F947E  f6c740                   test     bh, 0x40
006F9481  741a                     je       0x6f949d
006F9483  8b801c020000             mov      eax, dword ptr [eax + 0x21c]
006F9489  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F948F  50                       push     eax
006F9490  e8bb05e0ff               call     0x4f9a50
006F9495  84c0                     test     al, al
006F9497  0f84c6000000             je       0x6f9563
006F949D  8b16                     mov      edx, dword ptr [esi]
006F949F  8bce                     mov      ecx, esi
006F94A1  ff9284000000             call     dword ptr [edx + 0x84]
006F94A7  8a88b0060000             mov      cl, byte ptr [eax + 0x6b0]
006F94AD  84c9                     test     cl, cl
006F94AF  0f8496000000             je       0x6f954b
006F94B5  8b8660040000             mov      eax, dword ptr [esi + 0x460]
006F94BB  8b8e68040000             mov      ecx, dword ptr [esi + 0x468]
006F94C1  8b6c2474                 mov      ebp, dword ptr [esp + 0x74]
006F94C5  8dbe58040000             lea      edi, [esi + 0x458]
006F94CB  3bc8                     cmp      ecx, eax
006F94CD  7c22                     jl       0x6f94f1
006F94CF  8a4f0d                   mov      cl, byte ptr [edi + 0xd]
006F94D2  84c9                     test     cl, cl
006F94D4  7504                     jne      0x6f94da
006F94D6  85c0                     test     eax, eax
006F94D8  7526                     jne      0x6f9500
006F94DA  8b4f14                   mov      ecx, dword ptr [edi + 0x14]
006F94DD  85c9                     test     ecx, ecx
006F94DF  7e1f                     jle      0x6f9500
006F94E1  8b17                     mov      edx, dword ptr [edi]
006F94E3  03c8                     add      ecx, eax
006F94E5  6a00                     push     0
006F94E7  51                       push     ecx
006F94E8  8bcf                     mov      ecx, edi
006F94EA  ff5208                   call     dword ptr [edx + 8]
006F94ED  84c0                     test     al, al
006F94EF  740f                     je       0x6f9500
006F94F1  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F94F4  8b5704                   mov      edx, dword ptr [edi + 4]
006F94F7  8d4801                   lea      ecx, [eax + 1]
006F94FA  894f10                   mov      dword ptr [edi + 0x10], ecx
006F94FD  892c82                   mov      dword ptr [edx + eax*4], ebp
006F9500  8b8e48040000             mov      ecx, dword ptr [esi + 0x448]
006F9506  8b8650040000             mov      eax, dword ptr [esi + 0x450]
006F950C  8dbe40040000             lea      edi, [esi + 0x440]
006F9512  3bc1                     cmp      eax, ecx
006F9514  7c22                     jl       0x6f9538
006F9516  8a470d                   mov      al, byte ptr [edi + 0xd]
006F9519  84c0                     test     al, al
006F951B  7504                     jne      0x6f9521
006F951D  85c9                     test     ecx, ecx
006F951F  752a                     jne      0x6f954b
006F9521  8b4714                   mov      eax, dword ptr [edi + 0x14]
006F9524  85c0                     test     eax, eax
006F9526  7e23                     jle      0x6f954b
006F9528  8b17                     mov      edx, dword ptr [edi]
006F952A  03c1                     add      eax, ecx
006F952C  6a00                     push     0
006F952E  50                       push     eax
006F952F  8bcf                     mov      ecx, edi
006F9531  ff5208                   call     dword ptr [edx + 8]
006F9534  84c0                     test     al, al
006F9536  7413                     je       0x6f954b
006F9538  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F953B  8b5704                   mov      edx, dword ptr [edi + 4]
006F953E  8d4801                   lea      ecx, [eax + 1]
006F9541  894f10                   mov      dword ptr [edi + 0x10], ecx
006F9544  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
006F9548  890c82                   mov      dword ptr [edx + eax*4], ecx
006F954B  8b442418                 mov      eax, dword ptr [esp + 0x18]
006F954F  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F9553  3bc8                     cmp      ecx, eax
006F9555  7d0c                     jge      0x6f9563
006F9557  8b542474                 mov      edx, dword ptr [esp + 0x74]
006F955B  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F955F  89542420                 mov      dword ptr [esp + 0x20], edx
006F9563  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F9567  85c0                     test     eax, eax
006F9569  7524                     jne      0x6f958f
006F956B  8d442428                 lea      eax, [esp + 0x28]
006F956F  8bce                     mov      ecx, esi
006F9571  50                       push     eax
006F9572  e899f6ffff               call     0x6f8c10
006F9577  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F957B  89442418                 mov      dword ptr [esp + 0x18], eax
006F957F  3bc8                     cmp      ecx, eax
006F9581  7d0c                     jge      0x6f958f
006F9583  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
006F9587  89442430                 mov      dword ptr [esp + 0x30], eax
006F958B  894c2434                 mov      dword ptr [esp + 0x34], ecx
006F958F  8b7c2440                 mov      edi, dword ptr [esp + 0x40]
006F9593  8b44245a                 mov      eax, dword ptr [esp + 0x5a]
006F9597  8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
006F959B  8b542458                 mov      edx, dword ptr [esp + 0x58]
006F959F  03c1                     add      eax, ecx
006F95A1  03d7                     add      edx, edi
006F95A3  668944244a               mov      word ptr [esp + 0x4a], ax
006F95A8  6689542448               mov      word ptr [esp + 0x48], dx
006F95AD  8b542448                 mov      edx, dword ptr [esp + 0x48]
006F95B1  8d442428                 lea      eax, [esp + 0x28]
006F95B5  b9e8f78700               mov      ecx, 0x87f7e8
006F95BA  50                       push     eax
006F95BB  8954242c                 mov      dword ptr [esp + 0x2c], edx
006F95BF  e83cede6ff               call     0x568300
006F95C4  84c0                     test     al, al
006F95C6  0f8470010000             je       0x6f973c
006F95CC  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
006F95D0  8d542418                 lea      edx, [esp + 0x18]
006F95D4  51                       push     ecx
006F95D5  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F95D9  8d442478                 lea      eax, [esp + 0x78]
006F95DD  52                       push     edx
006F95DE  50                       push     eax
006F95DF  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F95E3  8d542434                 lea      edx, [esp + 0x34]
006F95E7  51                       push     ecx
006F95E8  52                       push     edx
006F95E9  50                       push     eax
006F95EA  53                       push     ebx
006F95EB  8bce                     mov      ecx, esi
006F95ED  e86ef3ffff               call     0x6f8960
006F95F2  84c0                     test     al, al
006F95F4  0f8416010000             je       0x6f9710
006F95FA  8b442474                 mov      eax, dword ptr [esp + 0x74]
006F95FE  85c0                     test     eax, eax
006F9600  0f840a010000             je       0x6f9710
006F9606  8a4c2478                 mov      cl, byte ptr [esp + 0x78]
006F960A  84c9                     test     cl, cl
006F960C  741d                     je       0x6f962b
006F960E  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9614  8b901c020000             mov      edx, dword ptr [eax + 0x21c]
006F961A  8b5230                   mov      edx, dword ptr [edx + 0x30]
006F961D  8bb900560000             mov      edi, dword ptr [ecx + 0x5600]
006F9623  3bd7                     cmp      edx, edi
006F9625  0f85e5000000             jne      0x6f9710
006F962B  f6c740                   test     bh, 0x40
006F962E  741a                     je       0x6f964a
006F9630  8b801c020000             mov      eax, dword ptr [eax + 0x21c]
006F9636  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F963C  50                       push     eax
006F963D  e80e04e0ff               call     0x4f9a50
006F9642  84c0                     test     al, al
006F9644  0f84c6000000             je       0x6f9710
006F964A  8b16                     mov      edx, dword ptr [esi]
006F964C  8bce                     mov      ecx, esi
006F964E  ff9284000000             call     dword ptr [edx + 0x84]
006F9654  8a88b0060000             mov      cl, byte ptr [eax + 0x6b0]
006F965A  84c9                     test     cl, cl
006F965C  0f8496000000             je       0x6f96f8
006F9662  8b8660040000             mov      eax, dword ptr [esi + 0x460]
006F9668  8b8e68040000             mov      ecx, dword ptr [esi + 0x468]
006F966E  8b6c2474                 mov      ebp, dword ptr [esp + 0x74]
006F9672  8dbe58040000             lea      edi, [esi + 0x458]
006F9678  3bc8                     cmp      ecx, eax
006F967A  7c22                     jl       0x6f969e
006F967C  8a4f0d                   mov      cl, byte ptr [edi + 0xd]
006F967F  84c9                     test     cl, cl
006F9681  7504                     jne      0x6f9687
006F9683  85c0                     test     eax, eax
006F9685  7526                     jne      0x6f96ad
006F9687  8b4f14                   mov      ecx, dword ptr [edi + 0x14]
006F968A  85c9                     test     ecx, ecx
006F968C  7e1f                     jle      0x6f96ad
006F968E  8b17                     mov      edx, dword ptr [edi]
006F9690  03c8                     add      ecx, eax
006F9692  6a00                     push     0
006F9694  51                       push     ecx
006F9695  8bcf                     mov      ecx, edi
006F9697  ff5208                   call     dword ptr [edx + 8]
006F969A  84c0                     test     al, al
006F969C  740f                     je       0x6f96ad
006F969E  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F96A1  8b5704                   mov      edx, dword ptr [edi + 4]
006F96A4  8d4801                   lea      ecx, [eax + 1]
006F96A7  894f10                   mov      dword ptr [edi + 0x10], ecx
006F96AA  892c82                   mov      dword ptr [edx + eax*4], ebp
006F96AD  8b8e48040000             mov      ecx, dword ptr [esi + 0x448]
006F96B3  8b8650040000             mov      eax, dword ptr [esi + 0x450]
006F96B9  8dbe40040000             lea      edi, [esi + 0x440]
006F96BF  3bc1                     cmp      eax, ecx
006F96C1  7c22                     jl       0x6f96e5
006F96C3  8a470d                   mov      al, byte ptr [edi + 0xd]
006F96C6  84c0                     test     al, al
006F96C8  7504                     jne      0x6f96ce
006F96CA  85c9                     test     ecx, ecx
006F96CC  752a                     jne      0x6f96f8
006F96CE  8b4714                   mov      eax, dword ptr [edi + 0x14]
006F96D1  85c0                     test     eax, eax
006F96D3  7e23                     jle      0x6f96f8
006F96D5  8b17                     mov      edx, dword ptr [edi]
006F96D7  03c1                     add      eax, ecx
006F96D9  6a00                     push     0
006F96DB  50                       push     eax
006F96DC  8bcf                     mov      ecx, edi
006F96DE  ff5208                   call     dword ptr [edx + 8]
006F96E1  84c0                     test     al, al
006F96E3  7413                     je       0x6f96f8
006F96E5  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F96E8  8b5704                   mov      edx, dword ptr [edi + 4]
006F96EB  8d4801                   lea      ecx, [eax + 1]
006F96EE  894f10                   mov      dword ptr [edi + 0x10], ecx
006F96F1  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
006F96F5  890c82                   mov      dword ptr [edx + eax*4], ecx
006F96F8  8b442418                 mov      eax, dword ptr [esp + 0x18]
006F96FC  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F9700  3bc8                     cmp      ecx, eax
006F9702  7d0c                     jge      0x6f9710
006F9704  8b542474                 mov      edx, dword ptr [esp + 0x74]
006F9708  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F970C  89542420                 mov      dword ptr [esp + 0x20], edx
006F9710  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F9714  85c0                     test     eax, eax
006F9716  7524                     jne      0x6f973c
006F9718  8d442428                 lea      eax, [esp + 0x28]
006F971C  8bce                     mov      ecx, esi
006F971E  50                       push     eax
006F971F  e8ecf4ffff               call     0x6f8c10
006F9724  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F9728  89442418                 mov      dword ptr [esp + 0x18], eax
006F972C  3bc8                     cmp      ecx, eax
006F972E  7d0c                     jge      0x6f973c
006F9730  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
006F9734  89442430                 mov      dword ptr [esp + 0x30], eax
006F9738  894c2434                 mov      dword ptr [esp + 0x34], ecx
006F973C  8b442440                 mov      eax, dword ptr [esp + 0x40]
006F9740  8b4c2424                 mov      ecx, dword ptr [esp + 0x24]
006F9744  40                       inc      eax
006F9745  3bc1                     cmp      eax, ecx
006F9747  89442440                 mov      dword ptr [esp + 0x40], eax
006F974B  0f8e8dfcffff             jle      0x6f93de
006F9751  8b442424                 mov      eax, dword ptr [esp + 0x24]
006F9755  bb01000000               mov      ebx, 1
006F975A  2bd8                     sub      ebx, eax
006F975C  3bd8                     cmp      ebx, eax
006F975E  0f8d7e030000             jge      0x6f9ae2
006F9764  8bd0                     mov      edx, eax
006F9766  f7da                     neg      edx
006F9768  6689542454               mov      word ptr [esp + 0x54], dx
006F976D  8b442458                 mov      eax, dword ptr [esp + 0x58]
006F9771  8b4c2454                 mov      ecx, dword ptr [esp + 0x54]
006F9775  8b54245a                 mov      edx, dword ptr [esp + 0x5a]
006F9779  03c8                     add      ecx, eax
006F977B  66894c244c               mov      word ptr [esp + 0x4c], cx
006F9780  03d3                     add      edx, ebx
006F9782  8d4c2428                 lea      ecx, [esp + 0x28]
006F9786  668954244e               mov      word ptr [esp + 0x4e], dx
006F978B  8b44244c                 mov      eax, dword ptr [esp + 0x4c]
006F978F  51                       push     ecx
006F9790  b9e8f78700               mov      ecx, 0x87f7e8
006F9795  8944242c                 mov      dword ptr [esp + 0x2c], eax
006F9799  e862ebe6ff               call     0x568300
006F979E  84c0                     test     al, al
006F97A0  0f847b010000             je       0x6f9921
006F97A6  8b54243c                 mov      edx, dword ptr [esp + 0x3c]
006F97AA  8d442418                 lea      eax, [esp + 0x18]
006F97AE  52                       push     edx
006F97AF  8b542430                 mov      edx, dword ptr [esp + 0x30]
006F97B3  8d4c2478                 lea      ecx, [esp + 0x78]
006F97B7  50                       push     eax
006F97B8  51                       push     ecx
006F97B9  8b4c2420                 mov      ecx, dword ptr [esp + 0x20]
006F97BD  8d442434                 lea      eax, [esp + 0x34]
006F97C1  52                       push     edx
006F97C2  8b942480000000           mov      edx, dword ptr [esp + 0x80]
006F97C9  50                       push     eax
006F97CA  51                       push     ecx
006F97CB  52                       push     edx
006F97CC  8bce                     mov      ecx, esi
006F97CE  e88df1ffff               call     0x6f8960
006F97D3  84c0                     test     al, al
006F97D5  0f841a010000             je       0x6f98f5
006F97DB  8b442474                 mov      eax, dword ptr [esp + 0x74]
006F97DF  85c0                     test     eax, eax
006F97E1  0f840e010000             je       0x6f98f5
006F97E7  8a4c2478                 mov      cl, byte ptr [esp + 0x78]
006F97EB  84c9                     test     cl, cl
006F97ED  741d                     je       0x6f980c
006F97EF  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F97F5  8b901c020000             mov      edx, dword ptr [eax + 0x21c]
006F97FB  8b5230                   mov      edx, dword ptr [edx + 0x30]
006F97FE  8bb900560000             mov      edi, dword ptr [ecx + 0x5600]
006F9804  3bd7                     cmp      edx, edi
006F9806  0f85e9000000             jne      0x6f98f5
006F980C  8b4c2470                 mov      ecx, dword ptr [esp + 0x70]
006F9810  f6c540                   test     ch, 0x40
006F9813  741a                     je       0x6f982f
006F9815  8b801c020000             mov      eax, dword ptr [eax + 0x21c]
006F981B  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9821  50                       push     eax
006F9822  e82902e0ff               call     0x4f9a50
006F9827  84c0                     test     al, al
006F9829  0f84c6000000             je       0x6f98f5
006F982F  8b16                     mov      edx, dword ptr [esi]
006F9831  8bce                     mov      ecx, esi
006F9833  ff9284000000             call     dword ptr [edx + 0x84]
006F9839  8a88b0060000             mov      cl, byte ptr [eax + 0x6b0]
006F983F  84c9                     test     cl, cl
006F9841  0f8496000000             je       0x6f98dd
006F9847  8b8660040000             mov      eax, dword ptr [esi + 0x460]
006F984D  8b8e68040000             mov      ecx, dword ptr [esi + 0x468]
006F9853  8b6c2474                 mov      ebp, dword ptr [esp + 0x74]
006F9857  8dbe58040000             lea      edi, [esi + 0x458]
006F985D  3bc8                     cmp      ecx, eax
006F985F  7c22                     jl       0x6f9883
006F9861  8a4f0d                   mov      cl, byte ptr [edi + 0xd]
006F9864  84c9                     test     cl, cl
006F9866  7504                     jne      0x6f986c
006F9868  85c0                     test     eax, eax
006F986A  7526                     jne      0x6f9892
006F986C  8b4f14                   mov      ecx, dword ptr [edi + 0x14]
006F986F  85c9                     test     ecx, ecx
006F9871  7e1f                     jle      0x6f9892
006F9873  8b17                     mov      edx, dword ptr [edi]
006F9875  03c8                     add      ecx, eax
006F9877  6a00                     push     0
006F9879  51                       push     ecx
006F987A  8bcf                     mov      ecx, edi
006F987C  ff5208                   call     dword ptr [edx + 8]
006F987F  84c0                     test     al, al
006F9881  740f                     je       0x6f9892
006F9883  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F9886  8b5704                   mov      edx, dword ptr [edi + 4]
006F9889  8d4801                   lea      ecx, [eax + 1]
006F988C  894f10                   mov      dword ptr [edi + 0x10], ecx
006F988F  892c82                   mov      dword ptr [edx + eax*4], ebp
006F9892  8b8e48040000             mov      ecx, dword ptr [esi + 0x448]
006F9898  8b8650040000             mov      eax, dword ptr [esi + 0x450]
006F989E  8dbe40040000             lea      edi, [esi + 0x440]
006F98A4  3bc1                     cmp      eax, ecx
006F98A6  7c22                     jl       0x6f98ca
006F98A8  8a470d                   mov      al, byte ptr [edi + 0xd]
006F98AB  84c0                     test     al, al
006F98AD  7504                     jne      0x6f98b3
006F98AF  85c9                     test     ecx, ecx
006F98B1  752a                     jne      0x6f98dd
006F98B3  8b4714                   mov      eax, dword ptr [edi + 0x14]
006F98B6  85c0                     test     eax, eax
006F98B8  7e23                     jle      0x6f98dd
006F98BA  8b17                     mov      edx, dword ptr [edi]
006F98BC  03c1                     add      eax, ecx
006F98BE  6a00                     push     0
006F98C0  50                       push     eax
006F98C1  8bcf                     mov      ecx, edi
006F98C3  ff5208                   call     dword ptr [edx + 8]
006F98C6  84c0                     test     al, al
006F98C8  7413                     je       0x6f98dd
006F98CA  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F98CD  8b5704                   mov      edx, dword ptr [edi + 4]
006F98D0  8d4801                   lea      ecx, [eax + 1]
006F98D3  894f10                   mov      dword ptr [edi + 0x10], ecx
006F98D6  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
006F98DA  890c82                   mov      dword ptr [edx + eax*4], ecx
006F98DD  8b442418                 mov      eax, dword ptr [esp + 0x18]
006F98E1  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F98E5  3bc8                     cmp      ecx, eax
006F98E7  7d0c                     jge      0x6f98f5
006F98E9  8b542474                 mov      edx, dword ptr [esp + 0x74]
006F98ED  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F98F1  89542420                 mov      dword ptr [esp + 0x20], edx
006F98F5  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F98F9  85c0                     test     eax, eax
006F98FB  7524                     jne      0x6f9921
006F98FD  8d442428                 lea      eax, [esp + 0x28]
006F9901  8bce                     mov      ecx, esi
006F9903  50                       push     eax
006F9904  e807f3ffff               call     0x6f8c10
006F9909  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F990D  89442418                 mov      dword ptr [esp + 0x18], eax
006F9911  3bc8                     cmp      ecx, eax
006F9913  7d0c                     jge      0x6f9921
006F9915  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
006F9919  89442430                 mov      dword ptr [esp + 0x30], eax
006F991D  894c2434                 mov      dword ptr [esp + 0x34], ecx
006F9921  8b542458                 mov      edx, dword ptr [esp + 0x58]
006F9925  8b442424                 mov      eax, dword ptr [esp + 0x24]
006F9929  8b4c245a                 mov      ecx, dword ptr [esp + 0x5a]
006F992D  03c2                     add      eax, edx
006F992F  03cb                     add      ecx, ebx
006F9931  6689442450               mov      word ptr [esp + 0x50], ax
006F9936  66894c2452               mov      word ptr [esp + 0x52], cx
006F993B  8b542450                 mov      edx, dword ptr [esp + 0x50]
006F993F  8d442428                 lea      eax, [esp + 0x28]
006F9943  b9e8f78700               mov      ecx, 0x87f7e8
006F9948  50                       push     eax
006F9949  8954242c                 mov      dword ptr [esp + 0x2c], edx
006F994D  e8aee9e6ff               call     0x568300
006F9952  84c0                     test     al, al
006F9954  0f847b010000             je       0x6f9ad5
006F995A  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
006F995E  8d542418                 lea      edx, [esp + 0x18]
006F9962  51                       push     ecx
006F9963  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F9967  8d442478                 lea      eax, [esp + 0x78]
006F996B  52                       push     edx
006F996C  50                       push     eax
006F996D  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F9971  8d542434                 lea      edx, [esp + 0x34]
006F9975  51                       push     ecx
006F9976  8b8c2480000000           mov      ecx, dword ptr [esp + 0x80]
006F997D  52                       push     edx
006F997E  50                       push     eax
006F997F  51                       push     ecx
006F9980  8bce                     mov      ecx, esi
006F9982  e8d9efffff               call     0x6f8960
006F9987  84c0                     test     al, al
006F9989  0f841a010000             je       0x6f9aa9
006F998F  8b442474                 mov      eax, dword ptr [esp + 0x74]
006F9993  85c0                     test     eax, eax
006F9995  0f840e010000             je       0x6f9aa9
006F999B  8a4c2478                 mov      cl, byte ptr [esp + 0x78]
006F999F  84c9                     test     cl, cl
006F99A1  741d                     je       0x6f99c0
006F99A3  8b961c020000             mov      edx, dword ptr [esi + 0x21c]
006F99A9  8b881c020000             mov      ecx, dword ptr [eax + 0x21c]
006F99AF  8b4930                   mov      ecx, dword ptr [ecx + 0x30]
006F99B2  8bba00560000             mov      edi, dword ptr [edx + 0x5600]
006F99B8  3bcf                     cmp      ecx, edi
006F99BA  0f85e9000000             jne      0x6f9aa9
006F99C0  8b4c2470                 mov      ecx, dword ptr [esp + 0x70]
006F99C4  f6c540                   test     ch, 0x40
006F99C7  741a                     je       0x6f99e3
006F99C9  8b901c020000             mov      edx, dword ptr [eax + 0x21c]
006F99CF  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F99D5  52                       push     edx
006F99D6  e87500e0ff               call     0x4f9a50
006F99DB  84c0                     test     al, al
006F99DD  0f84c6000000             je       0x6f9aa9
006F99E3  8b06                     mov      eax, dword ptr [esi]
006F99E5  8bce                     mov      ecx, esi
006F99E7  ff9084000000             call     dword ptr [eax + 0x84]
006F99ED  8a88b0060000             mov      cl, byte ptr [eax + 0x6b0]
006F99F3  84c9                     test     cl, cl
006F99F5  0f8496000000             je       0x6f9a91
006F99FB  8b8660040000             mov      eax, dword ptr [esi + 0x460]
006F9A01  8b8e68040000             mov      ecx, dword ptr [esi + 0x468]
006F9A07  8b6c2474                 mov      ebp, dword ptr [esp + 0x74]
006F9A0B  8dbe58040000             lea      edi, [esi + 0x458]
006F9A11  3bc8                     cmp      ecx, eax
006F9A13  7c22                     jl       0x6f9a37
006F9A15  8a4f0d                   mov      cl, byte ptr [edi + 0xd]
006F9A18  84c9                     test     cl, cl
006F9A1A  7504                     jne      0x6f9a20
006F9A1C  85c0                     test     eax, eax
006F9A1E  7526                     jne      0x6f9a46
006F9A20  8b4f14                   mov      ecx, dword ptr [edi + 0x14]
006F9A23  85c9                     test     ecx, ecx
006F9A25  7e1f                     jle      0x6f9a46
006F9A27  8b17                     mov      edx, dword ptr [edi]
006F9A29  03c8                     add      ecx, eax
006F9A2B  6a00                     push     0
006F9A2D  51                       push     ecx
006F9A2E  8bcf                     mov      ecx, edi
006F9A30  ff5208                   call     dword ptr [edx + 8]
006F9A33  84c0                     test     al, al
006F9A35  740f                     je       0x6f9a46
006F9A37  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F9A3A  8b5704                   mov      edx, dword ptr [edi + 4]
006F9A3D  8d4801                   lea      ecx, [eax + 1]
006F9A40  894f10                   mov      dword ptr [edi + 0x10], ecx
006F9A43  892c82                   mov      dword ptr [edx + eax*4], ebp
006F9A46  8b8e48040000             mov      ecx, dword ptr [esi + 0x448]
006F9A4C  8b8650040000             mov      eax, dword ptr [esi + 0x450]
006F9A52  8dbe40040000             lea      edi, [esi + 0x440]
006F9A58  3bc1                     cmp      eax, ecx
006F9A5A  7c22                     jl       0x6f9a7e
006F9A5C  8a470d                   mov      al, byte ptr [edi + 0xd]
006F9A5F  84c0                     test     al, al
006F9A61  7504                     jne      0x6f9a67
006F9A63  85c9                     test     ecx, ecx
006F9A65  752a                     jne      0x6f9a91
006F9A67  8b4714                   mov      eax, dword ptr [edi + 0x14]
006F9A6A  85c0                     test     eax, eax
006F9A6C  7e23                     jle      0x6f9a91
006F9A6E  8b17                     mov      edx, dword ptr [edi]
006F9A70  03c1                     add      eax, ecx
006F9A72  6a00                     push     0
006F9A74  50                       push     eax
006F9A75  8bcf                     mov      ecx, edi
006F9A77  ff5208                   call     dword ptr [edx + 8]
006F9A7A  84c0                     test     al, al
006F9A7C  7413                     je       0x6f9a91
006F9A7E  8b4710                   mov      eax, dword ptr [edi + 0x10]
006F9A81  8b5704                   mov      edx, dword ptr [edi + 4]
006F9A84  8d4801                   lea      ecx, [eax + 1]
006F9A87  894f10                   mov      dword ptr [edi + 0x10], ecx
006F9A8A  8b4c2418                 mov      ecx, dword ptr [esp + 0x18]
006F9A8E  890c82                   mov      dword ptr [edx + eax*4], ecx
006F9A91  8b442418                 mov      eax, dword ptr [esp + 0x18]
006F9A95  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F9A99  3bc8                     cmp      ecx, eax
006F9A9B  7d0c                     jge      0x6f9aa9
006F9A9D  8b542474                 mov      edx, dword ptr [esp + 0x74]
006F9AA1  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F9AA5  89542420                 mov      dword ptr [esp + 0x20], edx
006F9AA9  8b442420                 mov      eax, dword ptr [esp + 0x20]
006F9AAD  85c0                     test     eax, eax
006F9AAF  7524                     jne      0x6f9ad5
006F9AB1  8d442428                 lea      eax, [esp + 0x28]
006F9AB5  8bce                     mov      ecx, esi
006F9AB7  50                       push     eax
006F9AB8  e853f1ffff               call     0x6f8c10
006F9ABD  8b4c2430                 mov      ecx, dword ptr [esp + 0x30]
006F9AC1  89442418                 mov      dword ptr [esp + 0x18], eax
006F9AC5  3bc8                     cmp      ecx, eax
006F9AC7  7d0c                     jge      0x6f9ad5
006F9AC9  8b4c2428                 mov      ecx, dword ptr [esp + 0x28]
006F9ACD  89442430                 mov      dword ptr [esp + 0x30], eax
006F9AD1  894c2434                 mov      dword ptr [esp + 0x34], ecx
006F9AD5  8b442424                 mov      eax, dword ptr [esp + 0x24]
006F9AD9  43                       inc      ebx
006F9ADA  3bd8                     cmp      ebx, eax
006F9ADC  0f8c8bfcffff             jl       0x6f976d
006F9AE2  8b5c2420                 mov      ebx, dword ptr [esp + 0x20]
006F9AE6  8b4c2438                 mov      ecx, dword ptr [esp + 0x38]
006F9AEA  85db                     test     ebx, ebx
006F9AEC  7429                     je       0x6f9b17
006F9AEE  8bc1                     mov      eax, ecx
006F9AF0  8b7c2424                 mov      edi, dword ptr [esp + 0x24]
006F9AF4  99                       cdq      
006F9AF5  83e203                   and      edx, 3
006F9AF8  03c2                     add      eax, edx
006F9AFA  c1f802                   sar      eax, 2
006F9AFD  3bf8                     cmp      edi, eax
006F9AFF  7448                     je       0x6f9b49
006F9B01  8bc1                     mov      eax, ecx
006F9B03  99                       cdq      
006F9B04  2bc2                     sub      eax, edx
006F9B06  d1f8                     sar      eax, 1
006F9B08  3bf8                     cmp      edi, eax
006F9B0A  743d                     je       0x6f9b49
006F9B0C  eb0d                     jmp      0x6f9b1b
006F9B0E  8b5c2470                 mov      ebx, dword ptr [esp + 0x70]
006F9B12  e97cfaffff               jmp      0x6f9593
006F9B17  8b7c2424                 mov      edi, dword ptr [esp + 0x24]
006F9B1B  668b542434               mov      dx, word ptr [esp + 0x34]
006F9B20  663b1550eab000           cmp      dx, word ptr [0xb0ea50]
006F9B27  752c                     jne      0x6f9b55
006F9B29  668b442436               mov      ax, word ptr [esp + 0x36]
006F9B2E  663b0552eab000           cmp      ax, word ptr [0xb0ea52]
006F9B35  751e                     jne      0x6f9b55
006F9B37  47                       inc      edi
006F9B38  3bf9                     cmp      edi, ecx
006F9B3A  897c2424                 mov      dword ptr [esp + 0x24], edi
006F9B3E  0f8d5d020000             jge      0x6f9da1
006F9B44  e978f8ffff               jmp      0x6f93c1
006F9B49  5f                       pop      edi
006F9B4A  5e                       pop      esi
006F9B4B  8bc3                     mov      eax, ebx
006F9B4D  5d                       pop      ebp
006F9B4E  5b                       pop      ebx
006F9B4F  83c45c                   add      esp, 0x5c
006F9B52  c20c00                   ret      0xc
006F9B55  8d4c2434                 lea      ecx, [esp + 0x34]
006F9B59  51                       push     ecx
006F9B5A  b9e8f78700               mov      ecx, 0x87f7e8
006F9B5F  e83cbce6ff               call     0x5657a0
006F9B64  5f                       pop      edi
006F9B65  5e                       pop      esi
006F9B66  5d                       pop      ebp
006F9B67  5b                       pop      ebx
006F9B68  83c45c                   add      esp, 0x5c
006F9B6B  c20c00                   ret      0xc
006F9B6E  8a442414                 mov      al, byte ptr [esp + 0x14]
006F9B72  8a5c2478                 mov      bl, byte ptr [esp + 0x78]
006F9B76  a804                     test     al, 4
006F9B78  0f84d8000000             je       0x6f9c56
006F9B7E  a1a0e3a800               mov      eax, dword ptr [0xa8e3a0]
006F9B83  33ed                     xor      ebp, ebp
006F9B85  85c0                     test     eax, eax
006F9B87  0f8ec9000000             jle      0x6f9c56
006F9B8D  8b1594e3a800             mov      edx, dword ptr [0xa8e394]
006F9B93  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9B99  8b3caa                   mov      edi, dword ptr [edx + ebp*4]
006F9B9C  c744245000000000         mov      dword ptr [esp + 0x50], 0
006F9BA4  57                       push     edi
006F9BA5  e8e6fedfff               call     0x4f9a90
006F9BAA  84c0                     test     al, al
006F9BAC  7426                     je       0x6f9bd4
006F9BAE  8b06                     mov      eax, dword ptr [esi]
006F9BB0  8bce                     mov      ecx, esi
006F9BB2  ff9084000000             call     dword ptr [eax + 0x84]
006F9BB8  8a88c0060000             mov      cl, byte ptr [eax + 0x6c0]
006F9BBE  84c9                     test     cl, cl
006F9BC0  7512                     jne      0x6f9bd4
006F9BC2  8a8698020000             mov      al, byte ptr [esi + 0x298]
006F9BC8  84c0                     test     al, al
006F9BCA  7508                     jne      0x6f9bd4
006F9BCC  8a442413                 mov      al, byte ptr [esp + 0x13]
006F9BD0  84c0                     test     al, al
006F9BD2  7474                     je       0x6f9c48
006F9BD4  84db                     test     bl, bl
006F9BD6  7419                     je       0x6f9bf1
006F9BD8  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F9BDE  8b961c020000             mov      edx, dword ptr [esi + 0x21c]
006F9BE4  8b4130                   mov      eax, dword ptr [ecx + 0x30]
006F9BE7  8b8a00560000             mov      ecx, dword ptr [edx + 0x5600]
006F9BED  3bc1                     cmp      eax, ecx
006F9BEF  7557                     jne      0x6f9c48
006F9BF1  8b442470                 mov      eax, dword ptr [esp + 0x70]
006F9BF5  f6c440                   test     ah, 0x40
006F9BF8  7416                     je       0x6f9c10
006F9BFA  8b8f1c020000             mov      ecx, dword ptr [edi + 0x21c]
006F9C00  51                       push     ecx
006F9C01  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9C07  e844fedfff               call     0x4f9a50
006F9C0C  84c0                     test     al, al
006F9C0E  7438                     je       0x6f9c48
006F9C10  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F9C14  8b4c2470                 mov      ecx, dword ptr [esp + 0x70]
006F9C18  6890eab000               push     0xb0ea90
006F9C1D  8d542454                 lea      edx, [esp + 0x54]
006F9C21  6aff                     push     -1
006F9C23  52                       push     edx
006F9C24  57                       push     edi
006F9C25  6aff                     push     -1
006F9C27  50                       push     eax
006F9C28  51                       push     ecx
006F9C29  8bce                     mov      ecx, esi
006F9C2B  e870e0ffff               call     0x6f7ca0
006F9C30  84c0                     test     al, al
006F9C32  7414                     je       0x6f9c48
006F9C34  8b442450                 mov      eax, dword ptr [esp + 0x50]
006F9C38  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F9C3C  3bc1                     cmp      eax, ecx
006F9C3E  7e08                     jle      0x6f9c48
006F9C40  897c2420                 mov      dword ptr [esp + 0x20], edi
006F9C44  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F9C48  a1a0e3a800               mov      eax, dword ptr [0xa8e3a0]
006F9C4D  45                       inc      ebp
006F9C4E  3be8                     cmp      ebp, eax
006F9C50  0f8c37ffffff             jl       0x6f9b8d
006F9C56  f644247010               test     byte ptr [esp + 0x70], 0x10
006F9C5B  740a                     je       0x6f9c67
006F9C5D  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F9C61  0c04                     or       al, 4
006F9C63  89442414                 mov      dword ptr [esp + 0x14], eax
006F9C67  a188eca800               mov      eax, dword ptr [0xa8ec88]
006F9C6C  33db                     xor      ebx, ebx
006F9C6E  85c0                     test     eax, eax
006F9C70  0f8e2b010000             jle      0x6f9da1
006F9C76  8b6c2474                 mov      ebp, dword ptr [esp + 0x74]
006F9C7A  8b157ceca800             mov      edx, dword ptr [0xa8ec7c]
006F9C80  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9C86  8b3c9a                   mov      edi, dword ptr [edx + ebx*4]
006F9C89  c744247400000000         mov      dword ptr [esp + 0x74], 0
006F9C91  57                       push     edi
006F9C92  e8f9fddfff               call     0x4f9a90
006F9C97  84c0                     test     al, al
006F9C99  7478                     je       0x6f9d13
006F9C9B  6aff                     push     -1
006F9C9D  8bce                     mov      ecx, esi
006F9C9F  e8cc9cffff               call     0x6f3970
006F9CA4  85c0                     test     eax, eax
006F9CA6  7c6b                     jl       0x6f9d13
006F9CA8  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9CAE  e87d1ae1ff               call     0x50b730
006F9CB3  84c0                     test     al, al
006F9CB5  7532                     jne      0x6f9ce9
006F9CB7  85f6                     test     esi, esi
006F9CB9  742e                     je       0x6f9ce9
006F9CBB  8b06                     mov      eax, dword ptr [esi]
006F9CBD  8bce                     mov      ecx, esi
006F9CBF  ff502c                   call     dword ptr [eax + 0x2c]
006F9CC2  83f80f                   cmp      eax, 0xf
006F9CC5  7522                     jne      0x6f9ce9
006F9CC7  8b16                     mov      edx, dword ptr [esi]
006F9CC9  8bce                     mov      ecx, esi
006F9CCB  ff522c                   call     dword ptr [edx + 0x2c]
006F9CCE  83e80f                   sub      eax, 0xf
006F9CD1  f7d8                     neg      eax
006F9CD3  1bc0                     sbb      eax, eax
006F9CD5  f7d0                     not      eax
006F9CD7  23c6                     and      eax, esi
006F9CD9  8b80c0060000             mov      eax, dword ptr [eax + 0x6c0]
006F9CDF  8a88c30e0000             mov      cl, byte ptr [eax + 0xec3]
006F9CE5  84c9                     test     cl, cl
006F9CE7  752a                     jne      0x6f9d13
006F9CE9  8b16                     mov      edx, dword ptr [esi]
006F9CEB  8bce                     mov      ecx, esi
006F9CED  ff9284000000             call     dword ptr [edx + 0x84]
006F9CF3  8a88c0060000             mov      cl, byte ptr [eax + 0x6c0]
006F9CF9  84c9                     test     cl, cl
006F9CFB  7516                     jne      0x6f9d13
006F9CFD  8a8698020000             mov      al, byte ptr [esi + 0x298]
006F9D03  84c0                     test     al, al
006F9D05  750c                     jne      0x6f9d13
006F9D07  8a442413                 mov      al, byte ptr [esp + 0x13]
006F9D0B  84c0                     test     al, al
006F9D0D  0f8480000000             je       0x6f9d93
006F9D13  83bf9400000002           cmp      dword ptr [edi + 0x94], 2
006F9D1A  7577                     jne      0x6f9d93
006F9D1C  8a442478                 mov      al, byte ptr [esp + 0x78]
006F9D20  84c0                     test     al, al
006F9D22  7419                     je       0x6f9d3d
006F9D24  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F9D2A  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9D30  8b5030                   mov      edx, dword ptr [eax + 0x30]
006F9D33  8b8100560000             mov      eax, dword ptr [ecx + 0x5600]
006F9D39  3bd0                     cmp      edx, eax
006F9D3B  7556                     jne      0x6f9d93
006F9D3D  8b442470                 mov      eax, dword ptr [esp + 0x70]
006F9D41  f6c440                   test     ah, 0x40
006F9D44  7416                     je       0x6f9d5c
006F9D46  8b871c020000             mov      eax, dword ptr [edi + 0x21c]
006F9D4C  8b8e1c020000             mov      ecx, dword ptr [esi + 0x21c]
006F9D52  50                       push     eax
006F9D53  e8f8fcdfff               call     0x4f9a50
006F9D58  84c0                     test     al, al
006F9D5A  7437                     je       0x6f9d93
006F9D5C  8b4c243c                 mov      ecx, dword ptr [esp + 0x3c]
006F9D60  8b442414                 mov      eax, dword ptr [esp + 0x14]
006F9D64  55                       push     ebp
006F9D65  8d542478                 lea      edx, [esp + 0x78]
006F9D69  51                       push     ecx
006F9D6A  8b4c2478                 mov      ecx, dword ptr [esp + 0x78]
006F9D6E  52                       push     edx
006F9D6F  57                       push     edi
006F9D70  6aff                     push     -1
006F9D72  50                       push     eax
006F9D73  51                       push     ecx
006F9D74  8bce                     mov      ecx, esi
006F9D76  e825dfffff               call     0x6f7ca0
006F9D7B  84c0                     test     al, al
006F9D7D  7414                     je       0x6f9d93
006F9D7F  8b442474                 mov      eax, dword ptr [esp + 0x74]
006F9D83  8b4c241c                 mov      ecx, dword ptr [esp + 0x1c]
006F9D87  3bc1                     cmp      eax, ecx
006F9D89  7e08                     jle      0x6f9d93
006F9D8B  897c2420                 mov      dword ptr [esp + 0x20], edi
006F9D8F  8944241c                 mov      dword ptr [esp + 0x1c], eax
006F9D93  a188eca800               mov      eax, dword ptr [0xa8ec88]
006F9D98  43                       inc      ebx
006F9D99  3bd8                     cmp      ebx, eax
006F9D9B  0f8cd9feffff             jl       0x6f9c7a
