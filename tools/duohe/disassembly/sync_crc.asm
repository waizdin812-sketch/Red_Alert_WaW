# exe SHA256 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5; addresses are candidates, not validated hook sites
0064DAB0  8b0df83da800             mov      ecx, dword ptr [0xa83df8]
0064DAB6  83ec14                   sub      esp, 0x14
0064DAB9  33c0                     xor      eax, eax
0064DABB  53                       push     ebx
0064DABC  55                       push     ebp
0064DABD  56                       push     esi
0064DABE  33f6                     xor      esi, esi
0064DAC0  85c9                     test     ecx, ecx
0064DAC2  57                       push     edi
0064DAC3  a3fc51ac00               mov      dword ptr [0xac51fc], eax
0064DAC8  0f8e89000000             jle      0x64db57
0064DACE  a1ec3da800               mov      eax, dword ptr [0xa83dec]
0064DAD3  8b04b0                   mov      eax, dword ptr [eax + esi*4]
0064DAD6  8d889c000000             lea      ecx, [eax + 0x9c]
0064DADC  8bb89c000000             mov      edi, dword ptr [eax + 0x9c]
0064DAE2  8b5904                   mov      ebx, dword ptr [ecx + 4]
0064DAE5  8b5108                   mov      edx, dword ptr [ecx + 8]
0064DAE8  8d4c2410                 lea      ecx, [esp + 0x10]
0064DAEC  51                       push     ecx
0064DAED  8d8888030000             lea      ecx, [eax + 0x388]
0064DAF3  89542424                 mov      dword ptr [esp + 0x24], edx
0064DAF7  e8d4b8e7ff               call     0x4c93d0
0064DAFC  8b28                     mov      ebp, dword ptr [eax]
0064DAFE  b867666666               mov      eax, 0x66666667
0064DB03  f7eb                     imul     ebx
0064DB05  c1fa02                   sar      edx, 2
0064DB08  c1ed07                   shr      ebp, 7
0064DB0B  8bc2                     mov      eax, edx
0064DB0D  45                       inc      ebp
0064DB0E  c1e81f                   shr      eax, 0x1f
0064DB11  d1ed                     shr      ebp, 1
0064DB13  03d0                     add      edx, eax
0064DB15  81e5ff000000             and      ebp, 0xff
0064DB1B  c1e210                   shl      edx, 0x10
0064DB1E  b867666666               mov      eax, 0x66666667
0064DB23  03ea                     add      ebp, edx
0064DB25  f7ef                     imul     edi
0064DB27  c1fa02                   sar      edx, 2
0064DB2A  8bca                     mov      ecx, edx
0064DB2C  03d5                     add      edx, ebp
0064DB2E  c1e91f                   shr      ecx, 0x1f
0064DB31  03ca                     add      ecx, edx
0064DB33  8b15fc51ac00             mov      edx, dword ptr [0xac51fc]
0064DB39  8bc2                     mov      eax, edx
0064DB3B  c1e81f                   shr      eax, 0x1f
0064DB3E  8d0450                   lea      eax, [eax + edx*2]
0064DB41  03c1                     add      eax, ecx
0064DB43  8b0df83da800             mov      ecx, dword ptr [0xa83df8]
0064DB49  46                       inc      esi
0064DB4A  a3fc51ac00               mov      dword ptr [0xac51fc], eax
0064DB4F  3bf1                     cmp      esi, ecx
0064DB51  0f8c77ffffff             jl       0x64dace
0064DB57  8b0d18418b00             mov      ecx, dword ptr [0x8b4118]
0064DB5D  33db                     xor      ebx, ebx
0064DB5F  85c9                     test     ecx, ecx
0064DB61  0f8eb2000000             jle      0x64dc19
0064DB67  8b0d0c418b00             mov      ecx, dword ptr [0x8b410c]
0064DB6D  8b3c99                   mov      edi, dword ptr [ecx + ebx*4]
0064DB70  8d979c000000             lea      edx, [edi + 0x9c]
0064DB76  8baf9c000000             mov      ebp, dword ptr [edi + 0x9c]
0064DB7C  8b4204                   mov      eax, dword ptr [edx + 4]
0064DB7F  8944241c                 mov      dword ptr [esp + 0x1c], eax
0064DB83  8b4a08                   mov      ecx, dword ptr [edx + 8]
0064DB86  8d542410                 lea      edx, [esp + 0x10]
0064DB8A  894c2420                 mov      dword ptr [esp + 0x20], ecx
0064DB8E  52                       push     edx
0064DB8F  8d8f88030000             lea      ecx, [edi + 0x388]
0064DB95  e836b8e7ff               call     0x4c93d0
0064DB9A  8b30                     mov      esi, dword ptr [eax]
0064DB9C  8d442414                 lea      eax, [esp + 0x14]
0064DBA0  c1ee07                   shr      esi, 7
0064DBA3  46                       inc      esi
0064DBA4  50                       push     eax
0064DBA5  d1ee                     shr      esi, 1
0064DBA7  8d8fa0030000             lea      ecx, [edi + 0x3a0]
0064DBAD  81e6ff000000             and      esi, 0xff
0064DBB3  e818b8e7ff               call     0x4c93d0
0064DBB8  8b08                     mov      ecx, dword ptr [eax]
0064DBBA  b867666666               mov      eax, 0x66666667
0064DBBF  f76c241c                 imul     dword ptr [esp + 0x1c]
0064DBC3  c1fa02                   sar      edx, 2
0064DBC6  8bc2                     mov      eax, edx
0064DBC8  c1e81f                   shr      eax, 0x1f
0064DBCB  03d0                     add      edx, eax
0064DBCD  b867666666               mov      eax, 0x66666667
0064DBD2  8bfa                     mov      edi, edx
0064DBD4  f7ed                     imul     ebp
0064DBD6  c1e907                   shr      ecx, 7
0064DBD9  41                       inc      ecx
0064DBDA  d1e9                     shr      ecx, 1
0064DBDC  c1e710                   shl      edi, 0x10
0064DBDF  c1fa02                   sar      edx, 2
0064DBE2  81e1ff000000             and      ecx, 0xff
0064DBE8  03fe                     add      edi, esi
0064DBEA  8bc2                     mov      eax, edx
0064DBEC  03f9                     add      edi, ecx
0064DBEE  8b0dfc51ac00             mov      ecx, dword ptr [0xac51fc]
0064DBF4  c1e81f                   shr      eax, 0x1f
0064DBF7  03d0                     add      edx, eax
0064DBF9  8bc1                     mov      eax, ecx
0064DBFB  c1e81f                   shr      eax, 0x1f
0064DBFE  03d7                     add      edx, edi
0064DC00  8d0448                   lea      eax, [eax + ecx*2]
0064DC03  8b0d18418b00             mov      ecx, dword ptr [0x8b4118]
0064DC09  03c2                     add      eax, edx
0064DC0B  43                       inc      ebx
0064DC0C  3bd9                     cmp      ebx, ecx
0064DC0E  a3fc51ac00               mov      dword ptr [0xac51fc], eax
0064DC13  0f8c4effffff             jl       0x64db67
0064DC19  8b0d50eba800             mov      ecx, dword ptr [0xa8eb50]
0064DC1F  33f6                     xor      esi, esi
0064DC21  85c9                     test     ecx, ecx
0064DC23  0f8e8a000000             jle      0x64dcb3
0064DC29  8b0d44eba800             mov      ecx, dword ptr [0xa8eb44]
0064DC2F  8b04b1                   mov      eax, dword ptr [ecx + esi*4]
0064DC32  8d909c000000             lea      edx, [eax + 0x9c]
0064DC38  8bb89c000000             mov      edi, dword ptr [eax + 0x9c]
0064DC3E  8b5a04                   mov      ebx, dword ptr [edx + 4]
0064DC41  8b4a08                   mov      ecx, dword ptr [edx + 8]
0064DC44  8d542414                 lea      edx, [esp + 0x14]
0064DC48  894c2420                 mov      dword ptr [esp + 0x20], ecx
0064DC4C  52                       push     edx
0064DC4D  8d8888030000             lea      ecx, [eax + 0x388]
0064DC53  e878b7e7ff               call     0x4c93d0
0064DC58  8b28                     mov      ebp, dword ptr [eax]
0064DC5A  b867666666               mov      eax, 0x66666667
0064DC5F  f7eb                     imul     ebx
0064DC61  c1fa02                   sar      edx, 2
0064DC64  c1ed07                   shr      ebp, 7
0064DC67  8bc2                     mov      eax, edx
0064DC69  45                       inc      ebp
0064DC6A  c1e81f                   shr      eax, 0x1f
0064DC6D  d1ed                     shr      ebp, 1
0064DC6F  03d0                     add      edx, eax
0064DC71  81e5ff000000             and      ebp, 0xff
0064DC77  c1e210                   shl      edx, 0x10
0064DC7A  b867666666               mov      eax, 0x66666667
0064DC7F  03ea                     add      ebp, edx
0064DC81  f7ef                     imul     edi
0064DC83  c1fa02                   sar      edx, 2
0064DC86  8bca                     mov      ecx, edx
0064DC88  03d5                     add      edx, ebp
0064DC8A  c1e91f                   shr      ecx, 0x1f
0064DC8D  03ca                     add      ecx, edx
0064DC8F  8b15fc51ac00             mov      edx, dword ptr [0xac51fc]
0064DC95  8bc2                     mov      eax, edx
0064DC97  c1e81f                   shr      eax, 0x1f
0064DC9A  8d0450                   lea      eax, [eax + edx*2]
0064DC9D  03c1                     add      eax, ecx
0064DC9F  8b0d50eba800             mov      ecx, dword ptr [0xa8eb50]
0064DCA5  46                       inc      esi
0064DCA6  a3fc51ac00               mov      dword ptr [0xac51fc], eax
0064DCAB  3bf1                     cmp      esi, ecx
0064DCAD  0f8c76ffffff             jl       0x64dc29
0064DCB3  8b3d3802a800             mov      edi, dword ptr [0xa80238]
0064DCB9  85ff                     test     edi, edi
0064DCBB  7e27                     jle      0x64dce4
0064DCBD  8b152c02a800             mov      edx, dword ptr [0xa8022c]
0064DCC3  8b0a                     mov      ecx, dword ptr [edx]
0064DCC5  33db                     xor      ebx, ebx
0064DCC7  83c204                   add      edx, 4
0064DCCA  8a9941020000             mov      bl, byte ptr [ecx + 0x241]
0064DCD0  8bc8                     mov      ecx, eax
0064DCD2  c1e91f                   shr      ecx, 0x1f
0064DCD5  8bf3                     mov      esi, ebx
0064DCD7  8d0441                   lea      eax, [ecx + eax*2]
0064DCDA  03c6                     add      eax, esi
0064DCDC  4f                       dec      edi
0064DCDD  a3fc51ac00               mov      dword ptr [0xac51fc], eax
0064DCE2  75df                     jne      0x64dcc3
0064DCE4  bd70038a00               mov      ebp, 0x8a0370
0064DCE9  8b4500                   mov      eax, dword ptr [ebp]
0064DCEC  33ff                     xor      edi, edi
0064DCEE  85c0                     test     eax, eax
0064DCF0  897c2410                 mov      dword ptr [esp + 0x10], edi
0064DCF4  0f8e8f000000             jle      0x64dd89
0064DCFA  8b55f4                   mov      edx, dword ptr [ebp - 0xc]
0064DCFD  8b34ba                   mov      esi, dword ptr [edx + edi*4]
0064DD00  8bce                     mov      ecx, esi
0064DD02  8b06                     mov      eax, dword ptr [esi]
0064DD04  ff502c                   call     dword ptr [eax + 0x2c]
0064DD07  83f804                   cmp      eax, 4
0064DD0A  750f                     jne      0x64dd1b
0064DD0C  8b4e04                   mov      ecx, dword ptr [esi + 4]
0064DD0F  8d4604                   lea      eax, [esi + 4]
0064DD12  50                       push     eax
0064DD13  ff5110                   call     dword ptr [ecx + 0x10]
0064DD16  83f8fe                   cmp      eax, -2
0064DD19  745e                     je       0x64dd79
0064DD1B  8d969c000000             lea      edx, [esi + 0x9c]
0064DD21  8bce                     mov      ecx, esi
0064DD23  8b3a                     mov      edi, dword ptr [edx]
0064DD25  8b5a04                   mov      ebx, dword ptr [edx + 4]
0064DD28  8b4208                   mov      eax, dword ptr [edx + 8]
0064DD2B  8b16                     mov      edx, dword ptr [esi]
0064DD2D  89442420                 mov      dword ptr [esp + 0x20], eax
0064DD31  ff522c                   call     dword ptr [edx + 0x2c]
0064DD34  8bc8                     mov      ecx, eax
0064DD36  b867666666               mov      eax, 0x66666667
0064DD3B  f7eb                     imul     ebx
0064DD3D  c1fa02                   sar      edx, 2
0064DD40  8bc2                     mov      eax, edx
0064DD42  c1e81f                   shr      eax, 0x1f
0064DD45  03d0                     add      edx, eax
0064DD47  b867666666               mov      eax, 0x66666667
0064DD4C  c1e210                   shl      edx, 0x10
0064DD4F  03ca                     add      ecx, edx
0064DD51  f7ef                     imul     edi
0064DD53  c1fa02                   sar      edx, 2
0064DD56  8bc2                     mov      eax, edx
0064DD58  03d1                     add      edx, ecx
0064DD5A  c1e81f                   shr      eax, 0x1f
0064DD5D  03c2                     add      eax, edx
0064DD5F  8b15fc51ac00             mov      edx, dword ptr [0xac51fc]
0064DD65  8bca                     mov      ecx, edx
0064DD67  8b7c2410                 mov      edi, dword ptr [esp + 0x10]
0064DD6B  c1e91f                   shr      ecx, 0x1f
0064DD6E  8d0c51                   lea      ecx, [ecx + edx*2]
0064DD71  03c8                     add      ecx, eax
0064DD73  890dfc51ac00             mov      dword ptr [0xac51fc], ecx
0064DD79  8b4500                   mov      eax, dword ptr [ebp]
0064DD7C  47                       inc      edi
0064DD7D  3bf8                     cmp      edi, eax
0064DD7F  897c2410                 mov      dword ptr [esp + 0x10], edi
0064DD83  0f8c71ffffff             jl       0x64dcfa
0064DD89  83c518                   add      ebp, 0x18
0064DD8C  81fde8038a00             cmp      ebp, 0x8a03e8
0064DD92  0f8c51ffffff             jl       0x64dce9
0064DD98  a188f78700               mov      eax, dword ptr [0x87f788]
0064DD9D  33ed                     xor      ebp, ebp
0064DD9F  85c0                     test     eax, eax
0064DDA1  0f8e8c000000             jle      0x64de33
0064DDA7  8b157cf78700             mov      edx, dword ptr [0x87f77c]
0064DDAD  8b34aa                   mov      esi, dword ptr [edx + ebp*4]
0064DDB0  8bce                     mov      ecx, esi
0064DDB2  8b06                     mov      eax, dword ptr [esi]
0064DDB4  ff502c                   call     dword ptr [eax + 0x2c]
0064DDB7  83f804                   cmp      eax, 4
0064DDBA  750f                     jne      0x64ddcb
0064DDBC  8b4e04                   mov      ecx, dword ptr [esi + 4]
0064DDBF  8d4604                   lea      eax, [esi + 4]
0064DDC2  50                       push     eax
0064DDC3  ff5110                   call     dword ptr [ecx + 0x10]
0064DDC6  83f8fe                   cmp      eax, -2
0064DDC9  745a                     je       0x64de25
0064DDCB  8d969c000000             lea      edx, [esi + 0x9c]
0064DDD1  8bce                     mov      ecx, esi
0064DDD3  8b3a                     mov      edi, dword ptr [edx]
0064DDD5  8b5a04                   mov      ebx, dword ptr [edx + 4]
0064DDD8  8b4208                   mov      eax, dword ptr [edx + 8]
0064DDDB  8b16                     mov      edx, dword ptr [esi]
0064DDDD  89442420                 mov      dword ptr [esp + 0x20], eax
0064DDE1  ff522c                   call     dword ptr [edx + 0x2c]
0064DDE4  8bc8                     mov      ecx, eax
0064DDE6  b867666666               mov      eax, 0x66666667
0064DDEB  f7eb                     imul     ebx
0064DDED  c1fa02                   sar      edx, 2
0064DDF0  8bc2                     mov      eax, edx
0064DDF2  c1e81f                   shr      eax, 0x1f
0064DDF5  03d0                     add      edx, eax
0064DDF7  b867666666               mov      eax, 0x66666667
0064DDFC  c1e210                   shl      edx, 0x10
0064DDFF  03ca                     add      ecx, edx
0064DE01  f7ef                     imul     edi
0064DE03  c1fa02                   sar      edx, 2
0064DE06  8bc2                     mov      eax, edx
0064DE08  03d1                     add      edx, ecx
0064DE0A  c1e81f                   shr      eax, 0x1f
0064DE0D  03c2                     add      eax, edx
0064DE0F  8b15fc51ac00             mov      edx, dword ptr [0xac51fc]
0064DE15  8bca                     mov      ecx, edx
0064DE17  c1e91f                   shr      ecx, 0x1f
0064DE1A  8d0c51                   lea      ecx, [ecx + edx*2]
0064DE1D  03c8                     add      ecx, eax
0064DE1F  890dfc51ac00             mov      dword ptr [0xac51fc], ecx
0064DE25  a188f78700               mov      eax, dword ptr [0x87f788]
0064DE2A  45                       inc      ebp
0064DE2B  3be8                     cmp      ebp, eax
0064DE2D  0f8c74ffffff             jl       0x64dda7
0064DE33  8b1530b2a800             mov      edx, dword ptr [0xa8b230]
0064DE39  8d8a18020000             lea      ecx, [edx + 0x218]
0064DE3F  e83ce90000               call     0x65c780
0064DE44  8b15fc51ac00             mov      edx, dword ptr [0xac51fc]
0064DE4A  8bca                     mov      ecx, edx
0064DE4C  c1e91f                   shr      ecx, 0x1f
0064DE4F  8d0c51                   lea      ecx, [ecx + edx*2]
0064DE52  03c8                     add      ecx, eax
0064DE54  890dfc51ac00             mov      dword ptr [0xac51fc], ecx
0064DE5A  8b0d84eda800             mov      ecx, dword ptr [0xa8ed84]
0064DE60  81e1ff000080             and      ecx, 0x800000ff
0064DE66  7908                     jns      0x64de70
0064DE68  49                       dec      ecx
0064DE69  81c900ffffff             or       ecx, 0xffffff00
0064DE6F  41                       inc      ecx
0064DE70  e81b2c0000               call     0x650a90
0064DE75  5f                       pop      edi
0064DE76  5e                       pop      esi
0064DE77  5d                       pop      ebp
0064DE78  5b                       pop      ebx
0064DE79  83c414                   add      esp, 0x14
0064DE7C  c3                       ret      
0064DE7D  90                       nop      
0064DE7E  90                       nop      
0064DE7F  90                       nop      
