004D3920 mov      eax, 0x1f9c
004D3925 call     0x7ca650
004D392A mov      eax, dword ptr [esp + 0x1fa4]
004D3931 push     ebx
004D3932 push     ebp
004D3933 push     esi
004D3934 test     eax, eax
004D3936 mov      ebp, ecx
004D3938 jne      0x4d3944
004D393A mov      dword ptr [ebp + 0x5e0], 0xffffffff
004D3944 movsx    eax, word ptr [esp + 0x1fac]
004D394C movsx    ecx, word ptr [esp + 0x1fae]
004D3954 mov      edx, dword ptr [ebp]
004D3957 mov      dword ptr [esp + 0x20], 0
004D395F shl      eax, 8
004D3962 add      eax, 0x80
004D3967 shl      ecx, 8
004D396A mov      dword ptr [esp + 0x18], eax
004D396E add      ecx, 0x80
004D3974 lea      eax, [esp + 0x18]
004D3978 mov      dword ptr [esp + 0x1c], ecx
004D397C push     eax
004D397D mov      ecx, ebp
004D397F call     dword ptr [edx + 0x2cc]
004D3985 test     al, al
004D3987 jne      0x4d399f
004D3989 mov      dword ptr [ebp + 0x5e0], 0xffffffff
004D3993 pop      esi
004D3994 pop      ebp
004D3995 pop      ebx
004D3996 add      esp, 0x1f9c
004D399C ret      0xc
004D399F movsx    esi, word ptr [esp + 0x1fac]
004D39A7 mov      edx, dword ptr [ebp]
004D39AA push     edi
004D39AB movsx    edi, word ptr [esp + 0x1fb2]
004D39B3 lea      eax, [esp + 0x40]
004D39B7 mov      ecx, ebp
004D39B9 shl      esi, 8
004D39BC shl      edi, 8
004D39BF push     eax
004D39C0 add      esi, 0x80
004D39C6 add      edi, 0x80
004D39CC call     dword ptr [edx + 0x48]
004D39CF mov      ecx, dword ptr [eax + 8]
004D39D2 mov      edx, dword ptr [eax + 4]
004D39D5 mov      eax, dword ptr [eax]
004D39D7 sub      edx, edi
004D39D9 push     ecx
004D39DA sub      eax, esi
004D39DC push     edx
004D39DD push     eax
004D39DE lea      ecx, [esp + 0x40]
004D39E2 call     0x41c230
004D39E7 mov      ecx, dword ptr [eax]
004D39E9 sub      esp, 8
004D39EC mov      dword ptr [esp + 0x24], ecx
004D39F0 mov      edx, dword ptr [eax + 4]
004D39F3 fild     dword ptr [esp + 0x24]
004D39F7 mov      eax, dword ptr [eax + 8]
004D39FA mov      dword ptr [esp + 0x28], edx
004D39FE fild     dword ptr [esp + 0x28]
004D3A02 mov      dword ptr [esp + 0x2c], eax
004D3A06 fild     dword ptr [esp + 0x2c]
004D3A0A fld      st(0)
004D3A0C fmul     st(1)
004D3A0E fld      st(2)
004D3A10 fmul     st(3)
004D3A12 faddp    st(1)
004D3A14 fld      st(3)
004D3A16 fmul     st(4)
004D3A18 faddp    st(1)
004D3A1A fstp     qword ptr [esp]
004D3A1D fstp     st(0)
004D3A1F fstp     st(0)
004D3A21 fstp     st(0)
004D3A23 call     0x4cac40
004D3A28 add      esp, 8
004D3A2B call     0x7c5f00
004D3A30 mov      ecx, dword ptr [ebp + 0x5d4]
004D3A36 mov      esi, eax
004D3A38 test     ecx, ecx
004D3A3A mov      dword ptr [esp + 0x28], esi
004D3A3E je       0x4d3a4b
004D3A40 call     0x6f03b0
004D3A45 mov      dword ptr [esp + 0x14], eax
004D3A49 jmp      0x4d3a5b
004D3A4B mov      ecx, dword ptr [0x8871e0]
004D3A51 mov      edx, dword ptr [ecx + 0x1718]
004D3A57 mov      dword ptr [esp + 0x14], edx
004D3A5B mov      eax, dword ptr [ebp]
004D3A5E mov      ecx, ebp
004D3A60 call     dword ptr [eax + 0x84]
004D3A66 mov      bl, byte ptr [eax + 0xc94]
004D3A6C mov      edi, dword ptr [ebp]
004D3A6F push     1
004D3A71 push     0
004D3A73 push     -1
004D3A75 lea      ecx, [esp + 0x1fbc]
004D3A7C push     -1
004D3A7E push     ecx
004D3A7F mov      ecx, 0x87f7e8
004D3A84 call     0x5657a0
004D3A89 push     eax
004D3A8A mov      ecx, ebp
004D3A8C call     dword ptr [edi + 0x1ac]
004D3A92 cmp      eax, 6
004D3A95 jne      0x4d3cdd
004D3A9B cmp      esi, dword ptr [esp + 0x14]
004D3A9F jle      0x4d3e0a
004D3AA5 test     bl, bl
004D3AA7 jne      0x4d3e0a
004D3AAD mov      edx, dword ptr [ebp]
004D3AB0 mov      ecx, ebp
004D3AB2 call     dword ptr [edx + 0x84]
004D3AB8 mov      eax, dword ptr [eax + 0x5b4]
004D3ABE mov      edx, dword ptr [ebp]
004D3AC1 mov      ecx, ebp
004D3AC3 mov      esi, dword ptr [eax*4 + 0x7e8bf0]
004D3ACA call     dword ptr [edx + 0x84]
004D3AD0 mov      cl, byte ptr [eax + 0xd2c]
004D3AD6 test     cl, cl
004D3AD8 je       0x4d3afc
004D3ADA lea      eax, [esp + 0x1fb0]
004D3AE1 mov      ecx, 0x87f7e8
004D3AE6 push     eax
004D3AE7 call     0x5657a0
004D3AEC mov      ecx, eax
004D3AEE call     0x486ff0
004D3AF3 test     al, al
004D3AF5 mov      byte ptr [esp + 0x14], 1
004D3AFA jne      0x4d3b01
004D3AFC mov      byte ptr [esp + 0x14], 0
004D3B01 mov      edx, dword ptr [ebp]
004D3B04 mov      bl, byte ptr [ebp + 0x8c]
004D3B0A push     0
004D3B0C lea      eax, [esp + 0x34]
004D3B10 mov      edi, 1
004D3B15 push     0
004D3B17 push     eax
004D3B18 mov      ecx, ebp
004D3B1A mov      dword ptr [esp + 0x2c], edi
004D3B1E call     dword ptr [edx + 0x1b8]
004D3B24 mov      ecx, dword ptr [esp + 0x1c]
004D3B28 push     eax
004D3B29 push     edi
004D3B2A push     ecx
004D3B2B push     edi
004D3B2C mov      edx, edi
004D3B2E mov      eax, dword ptr [ebp]
004D3B31 push     0
004D3B33 push     edx
004D3B34 push     edi
004D3B35 push     ebx
004D3B36 push     esi
004D3B37 push     ebx
004D3B38 lea      ecx, [esp + 0x48]
004D3B3C push     esi
004D3B3D push     ecx
004D3B3E mov      ecx, ebp
004D3B40 call     dword ptr [eax + 0x1b8]
004D3B46 push     eax
004D3B47 mov      ecx, 0x87f7e8
004D3B4C call     0x56d230
004D3B51 mov      edx, dword ptr [ebp]
004D3B54 push     eax
004D3B55 mov      ecx, ebp
004D3B57 call     dword ptr [edx + 0x84]
004D3B5D mov      eax, dword ptr [eax + 0x67c]
004D3B63 lea      ecx, [esp + 0x1fe0]
004D3B6A push     eax
004D3B6B lea      edx, [esp + 0x60]
004D3B6F push     ecx
004D3B70 push     edx
004D3B71 mov      ecx, 0x87f7e8
004D3B76 call     0x56dc20
004D3B7B mov      eax, dword ptr [eax]
004D3B7D movsx    esi, word ptr [esp + 0x1fb2]
004D3B85 mov      dword ptr [esp + 0x10], eax
004D3B89 movsx    edi, word ptr [esp + 0x12]
004D3B8E mov      eax, edi
004D3B90 movsx    ebx, word ptr [esp + 0x1fb0]
004D3B98 sub      eax, esi
004D3B9A cdq      
004D3B9B mov      ecx, eax
004D3B9D movsx    eax, word ptr [esp + 0x10]
004D3BA2 xor      ecx, edx
004D3BA4 mov      dword ptr [esp + 0x30], eax
004D3BA8 sub      eax, ebx
004D3BAA sub      ecx, edx
004D3BAC cdq      
004D3BAD xor      eax, edx
004D3BAF sub      eax, edx
004D3BB1 cmp      eax, ecx
004D3BB3 mov      dword ptr [esp + 0x18], eax
004D3BB7 jg       0x4d3bbd
004D3BB9 mov      dword ptr [esp + 0x18], ecx
004D3BBD mov      cx, word ptr [esp + 0x10]
004D3BC2 cmp      cx, word ptr [0x8b3d88]
004D3BC9 jne      0x4d3bdd
004D3BCB mov      dx, word ptr [esp + 0x12]
004D3BD0 cmp      dx, word ptr [0x8b3d8a]
004D3BD7 je       0x4d3e0a
004D3BDD mov      eax, dword ptr [esp + 0x30]
004D3BE1 sub      esp, 8
004D3BE4 shl      edi, 8
004D3BE7 shl      esi, 8
004D3BEA shl      eax, 8
004D3BED add      edi, 0x80
004D3BF3 add      esi, 0x80
004D3BF9 shl      ebx, 8
004D3BFC add      eax, 0x80
004D3C01 add      ebx, 0x80
004D3C07 sub      esi, edi
004D3C09 sub      ebx, eax
004D3C0B mov      dword ptr [esp + 0x28], esi
004D3C0F mov      dword ptr [esp + 0x24], ebx
004D3C13 fild     dword ptr [esp + 0x28]
004D3C17 fild     dword ptr [esp + 0x24]
004D3C1B fld      st(0)
004D3C1D fmul     st(1)
004D3C1F fld      st(2)
004D3C21 fmul     st(3)
004D3C23 faddp    st(1)
004D3C25 fstp     qword ptr [esp]
004D3C28 fstp     st(0)
004D3C2A fstp     st(0)
004D3C2C call     0x4cac40
004D3C31 add      esp, 8
004D3C34 call     0x7c5f00
004D3C39 cmp      eax, dword ptr [esp + 0x28]
004D3C3D jge      0x4d3e0a
004D3C43 mov      al, byte ptr [esp + 0x14]
004D3C47 mov      ecx, 0x87f7e8
004D3C4C neg      al
004D3C4E sbb      eax, eax
004D3C50 neg      eax
004D3C52 dec      eax
004D3C53 push     eax
004D3C54 lea      eax, [esp + 0x1fb4]
004D3C5B push     eax
004D3C5C call     0x5657a0
004D3C61 mov      ecx, dword ptr [eax + 0x140]
004D3C67 lea      edx, [esp + 0x14]
004D3C6B shr      ecx, 8
004D3C6E and      cl, 1
004D3C71 push     ecx
004D3C72 push     edx
004D3C73 mov      ecx, 0x87f7e8
004D3C78 call     0x5657a0
004D3C7D mov      eax, dword ptr [eax + 0x140]
004D3C83 lea      ecx, [esp + 0x1fb8]
004D3C8A shr      eax, 8
004D3C8D and      al, 1
004D3C8F lea      edx, [esp + 0x18]
004D3C93 push     eax
004D3C94 push     ebp
004D3C95 push     ecx
004D3C96 push     edx
004D3C97 mov      ecx, 0x87e8b8
004D3C9C call     0x42d170
004D3CA1 mov      ecx, dword ptr [esp + 0x18]
004D3CA5 add      ecx, 6
004D3CA8 cmp      eax, ecx
004D3CAA jg       0x4d3e0a
004D3CB0 mov      esi, dword ptr [ebp]
004D3CB3 lea      edx, [esp + 0x10]
004D3CB7 push     1
004D3CB9 push     edx
004D3CBA mov      ecx, 0x87f7e8
004D3CBF call     0x5657a0
004D3CC4 push     eax
004D3CC5 mov      ecx, ebp
004D3CC7 call     dword ptr [esi + 0x480]
004D3CCD mov      eax, dword ptr [esp + 0x10]
004D3CD1 mov      dword ptr [esp + 0x1fb0], eax
004D3CD8 jmp      0x4d3e0a
004D3CDD cmp      eax, 7
004D3CE0 jne      0x4d3e0a
004D3CE6 test     bl, bl
004D3CE8 jne      0x4d3e0a
004D3CEE lea      ecx, [esp + 0x1fb0]
004D3CF5 push     ecx
004D3CF6 mov      ecx, 0x87f7e8
004D3CFB call     0x5657a0
004D3D00 mov      ecx, eax
004D3D02 call     0x47c520
004D3D07 test     eax, eax
004D3D09 je       0x4d3e0a
004D3D0F mov      edx, dword ptr [ebp]
004D3D12 mov      ecx, ebp
004D3D14 call     dword ptr [edx + 0x84]
004D3D1A mov      eax, dword ptr [eax + 0x5b4]
004D3D20 mov      edx, dword ptr [ebp]
004D3D23 mov      ecx, ebp
004D3D25 mov      esi, dword ptr [eax*4 + 0x7e8bf0]
004D3D2C call     dword ptr [edx + 0x84]
004D3D32 mov      cl, byte ptr [eax + 0xd2c]
004D3D38 test     cl, cl
004D3D3A je       0x4d3d5e
004D3D3C lea      eax, [esp + 0x1fb0]
004D3D43 mov      ecx, 0x87f7e8
004D3D48 push     eax
004D3D49 call     0x5657a0
004D3D4E mov      ecx, eax
004D3D50 call     0x486ff0
004D3D55 test     al, al
004D3D57 mov      byte ptr [esp + 0x18], 1
004D3D5C jne      0x4d3d63
004D3D5E mov      byte ptr [esp + 0x18], 0
004D3D63 mov      edx, dword ptr [ebp]
004D3D66 mov      bl, byte ptr [ebp + 0x8c]
004D3D6C push     0
004D3D6E lea      eax, [esp + 0x30]
004D3D72 mov      edi, 1
004D3D77 push     0
004D3D79 push     eax
004D3D7A mov      ecx, ebp
004D3D7C mov      dword ptr [esp + 0x2c], edi
004D3D80 call     dword ptr [edx + 0x1b8]
004D3D86 mov      ecx, dword ptr [esp + 0x20]
004D3D8A push     eax
004D3D8B push     edi
004D3D8C push     ecx
004D3D8D push     edi
004D3D8E mov      edx, edi
004D3D90 mov      eax, dword ptr [ebp]
004D3D93 push     0
004D3D95 push     edx
004D3D96 push     edi
004D3D97 push     ebx
004D3D98 push     esi
004D3D99 push     ebx
004D3D9A lea      ecx, [esp + 0x58]
004D3D9E push     esi
004D3D9F push     ecx
004D3DA0 mov      ecx, ebp
004D3DA2 call     dword ptr [eax + 0x1b8]
004D3DA8 push     eax
004D3DA9 mov      ecx, 0x87f7e8
004D3DAE call     0x56d230
004D3DB3 mov      edx, dword ptr [ebp]
004D3DB6 push     eax
004D3DB7 mov      ecx, ebp
004D3DB9 call     dword ptr [edx + 0x84]
004D3DBF mov      eax, dword ptr [eax + 0x67c]
004D3DC5 lea      ecx, [esp + 0x1fe0]
004D3DCC push     eax
004D3DCD lea      edx, [esp + 0x64]
004D3DD1 push     ecx
004D3DD2 push     edx
004D3DD3 mov      ecx, 0x87f7e8
004D3DD8 call     0x56dc20
004D3DDD mov      eax, dword ptr [eax]
004D3DDF mov      esi, dword ptr [ebp]
004D3DE2 lea      ecx, [esp + 0x14]
004D3DE6 push     edi
004D3DE7 push     ecx
004D3DE8 mov      ecx, 0x87f7e8
004D3DED mov      dword ptr [esp + 0x1c], eax
004D3DF1 call     0x5657a0
004D3DF6 push     eax
004D3DF7 mov      ecx, ebp
004D3DF9 call     dword ptr [esi + 0x480]
004D3DFF mov      edx, dword ptr [esp + 0x14]
004D3E03 mov      dword ptr [esp + 0x1fb0], edx
004D3E0A mov      eax, dword ptr [ebp]
004D3E0D push     0
004D3E0F mov      ecx, ebp
004D3E11 call     dword ptr [eax + 0x124]
004D3E17 mov      ebx, dword ptr [esp + 0x1fb4]
004D3E1E test     ebx, ebx
004D3E20 jne      0x4d3e2c
004D3E22 mov      dword ptr [ebp + 0x5e0], 0xffffffff
004D3E2C mov      ecx, dword ptr [esp + 0x1fb8]
004D3E33 lea      edx, [esp + 0x6c]
004D3E37 push     ecx
004D3E38 push     ebx
004D3E39 push     0
004D3E3B push     0x7d0
004D3E40 lea      eax, [esp + 0x1fc0]
004D3E47 push     edx
004D3E48 push     eax
004D3E49 mov      ecx, ebp
004D3E4B call     0x4cbba0
004D3E50 mov      edi, eax
004D3E52 test     edi, edi
004D3E54 mov      dword ptr [esp + 0x14], edi
004D3E58 je       0x4d3ea5
004D3E5A mov      eax, dword ptr [edi + 4]
004D3E5D test     eax, eax
004D3E5F je       0x4d3ea5
004D3E61 mov      edx, dword ptr [ebp]
004D3E64 mov      esi, edi
004D3E66 mov      ecx, 8
004D3E6B lea      edi, [esp + 0x4c]
004D3E6F rep movsd dword ptr es:[edi], dword ptr [esi]
004D3E71 lea      eax, [esp + 0x4c]
004D3E75 mov      ecx, ebp
004D3E77 push     eax
004D3E78 call     dword ptr [edx + 0x540]
004D3E7E mov      ecx, dword ptr [esp + 0x14]
004D3E82 mov      eax, 0x18
004D3E87 sub      eax, ebx
004D3E89 mov      ecx, dword ptr [ecx + 8]
004D3E8C cmp      ecx, eax
004D3E8E jge      0x4d3e92
004D3E90 mov      eax, ecx
004D3E92 mov      ecx, eax
004D3E94 lea      esi, [esp + 0x6c]
004D3E98 lea      edi, [ebp + ebx*4 + 0x5e0]
004D3E9F rep movsd dword ptr es:[edi], dword ptr [esi]
004D3EA1 mov      edi, dword ptr [esp + 0x14]
004D3EA5 mov      edx, dword ptr [ebp]
004D3EA8 push     1
004D3EAA mov      ecx, ebp
004D3EAC call     dword ptr [edx + 0x124]
004D3EB2 mov      eax, dword ptr [0xa8ed84]
004D3EB7 lea      ebx, [ebp + 0x640]
004D3EBD mov      edx, ebx
004D3EBF xor      ecx, ecx
004D3EC1 mov      dword ptr [edx], eax
004D3EC3 mov      eax, dword ptr [esp + 0x38]
004D3EC7 mov      dword ptr [edx + 4], eax
004D3ECA mov      dword ptr [edx + 8], ecx
004D3ECD mov      edx, dword ptr [ebp]
004D3ED0 mov      ecx, ebp
004D3ED2 call     dword ptr [edx + 0x2c]
004D3ED5 cmp      eax, 1
004D3ED8 jne      0x4d3feb
004D3EDE cmp      dword ptr [ebp + 0x5e0], -1
004D3EE5 je       0x4d3feb
004D3EEB mov      esi, dword ptr [ebp + 0x6c8]
004D3EF1 xor      eax, eax
004D3EF3 test     edi, edi
004D3EF5 je       0x4d3efd
004D3EF7 mov      eax, dword ptr [edi + 8]
004D3EFA sub      eax, 2
004D3EFD mov      ecx, dword ptr [esp + 0x1fb0]
004D3F04 test     esi, esi
004D3F06 mov      dword ptr [esp + 0x10], ecx
004D3F0A je       0x4d3feb
004D3F10 mov      cl, byte ptr [ebp + 0x6d0]
004D3F16 test     cl, cl
004D3F18 jne      0x4d3feb
004D3F1E lea      edx, [esp + eax*4 + 0x6c]
004D3F22 mov      dword ptr [esp + 0x28], edx
004D3F26 lea      eax, [esp + 0x10]
004D3F2A mov      ecx, 0x87f7e8
004D3F2F push     eax
004D3F30 call     0x5657a0
004D3F35 mov      ecx, dword ptr [esp + 0x28]
004D3F39 mov      edx, dword ptr [ecx]
004D3F3B add      edx, 4
004D3F3E and      edx, 0x80000007
004D3F44 jns      0x4d3f4b
004D3F46 dec      edx
004D3F47 or       edx, 0xfffffff8
004D3F4A inc      edx
004D3F4B push     edx
004D3F4C mov      ecx, eax
004D3F4E call     0x481810
004D3F53 mov      eax, dword ptr [eax + 0x24]
004D3F56 mov      dword ptr [esp + 0x10], eax
004D3F5A mov      ecx, dword ptr [esi + 0x5a4]
004D3F60 test     ecx, ecx
004D3F62 je       0x4d3f9f
004D3F64 mov      edx, dword ptr [ecx]
004D3F66 lea      eax, [esp + 0x34]
004D3F6A push     0
004D3F6C push     eax
004D3F6D call     dword ptr [edx + 0x4c]
004D3F70 mov      edi, eax
004D3F72 mov      eax, dword ptr [edi]
004D3F74 cdq      
004D3F75 and      edx, 0xff
004D3F7B add      eax, edx
004D3F7D mov      ecx, eax
004D3F7F mov      eax, dword ptr [edi + 4]
004D3F82 cdq      
004D3F83 and      edx, 0xff
004D3F89 add      eax, edx
004D3F8B sar      ecx, 8
004D3F8E sar      eax, 8
004D3F91 cmp      cx, word ptr [esp + 0x10]
004D3F96 jne      0x4d3f9f
004D3F98 cmp      ax, word ptr [esp + 0x12]
004D3F9D je       0x4d3fd9
004D3F9F mov      edx, dword ptr [esi]
004D3FA1 push     0
004D3FA3 push     2
004D3FA5 mov      ecx, esi
004D3FA7 call     dword ptr [edx + 0x1e8]
004D3FAD mov      edi, dword ptr [esi]
004D3FAF lea      eax, [esp + 0x10]
004D3FB3 push     1
004D3FB5 push     eax
004D3FB6 mov      ecx, 0x87f7e8
004D3FBB call     0x5657a0
004D3FC0 push     eax
004D3FC1 mov      ecx, esi
004D3FC3 call     dword ptr [edi + 0x480]
004D3FC9 mov      ecx, dword ptr [esp + 0x10]
004D3FCD push     0
004D3FCF push     0
004D3FD1 push     ecx
004D3FD2 mov      ecx, esi
004D3FD4 call     0x4d3920
004D3FD9 mov      esi, dword ptr [esi + 0x6c8]
004D3FDF test     esi, esi
004D3FE1 jne      0x4d3f26
004D3FE7 mov      edi, dword ptr [esp + 0x14]
004D3FEB test     edi, edi
004D3FED pop      edi
004D3FEE je       0x4d4016
004D3FF0 mov      edx, dword ptr [ebp]
004D3FF3 lea      eax, [esp + 0x28]
004D3FF7 push     eax
004D3FF8 mov      ecx, ebp
004D3FFA call     dword ptr [edx + 0x1b8]
004D4000 mov      ecx, dword ptr [eax]
004D4002 pop      esi
004D4003 mov      dword ptr [ebp + 0x558], ecx
004D4009 pop      ebp
004D400A mov      al, 1
004D400C pop      ebx
004D400D add      esp, 0x1f9c
004D4013 ret      0xc
004D4016 mov      edx, dword ptr [0x8871e0]
004D401C mov      esi, dword ptr [0xa8ed84]
004D4022 fld      qword ptr [edx + 0x1760]
004D4028 fmul     qword ptr [0x7e27f8]
004D402E call     0x7c5f00
004D4033 mov      ecx, dword ptr [esp + 0x34]
004D4037 mov      edx, dword ptr [ebp]
004D403A mov      dword ptr [ebx], esi
004D403C mov      dword ptr [ebx + 4], ecx
004D403F mov      ecx, ebp
004D4041 mov      dword ptr [ebx + 8], eax
004D4044 call     dword ptr [edx + 0x500]
004D404A lea      eax, [ebp + 0x9c]
004D4050 mov      edx, eax
004D4052 mov      eax, dword ptr [edx]
004D4054 mov      ecx, dword ptr [edx + 4]
004D4057 mov      edx, dword ptr [edx + 8]
004D405A mov      dword ptr [esp + 0x38], edx
004D405E cdq      
004D405F and      edx, 0xff
004D4065 add      eax, edx
004D4067 mov      esi, eax
004D4069 mov      eax, ecx
004D406B cdq      
004D406C movsx    ecx, word ptr [esp + 0x1fae]
004D4074 and      edx, 0xff
004D407A add      eax, edx
004D407C sar      eax, 8
004D407F movsx    eax, ax
004D4082 sub      eax, ecx
004D4084 cdq      
004D4085 mov      ecx, eax
004D4087 xor      ecx, edx
004D4089 sar      esi, 8
004D408C sub      ecx, edx
004D408E movsx    edx, word ptr [esp + 0x1fac]
004D4096 movsx    eax, si
004D4099 sub      eax, edx
004D409B cdq      
004D409C xor      eax, edx
004D409E sub      eax, edx
004D40A0 cmp      eax, ecx
004D40A2 jg       0x4d40a6
004D40A4 mov      eax, ecx
004D40A6 cmp      eax, 1
004D40A9 jg       0x4d40da
004D40AB mov      al, byte ptr [ebp + 0x8c]
004D40B1 test     al, al
004D40B3 jne      0x4d41e5
004D40B9 lea      eax, [esp + 0x1fac]
004D40C0 mov      ecx, 0x87f7e8
004D40C5 push     eax
004D40C6 call     0x5657a0
004D40CB mov      ecx, dword ptr [eax + 0x140]
004D40D1 test     ch, 1
004D40D4 je       0x4d41e5
004D40DA mov      eax, dword ptr [ebp + 0x5d4]
004D40E0 test     eax, eax
004D40E2 je       0x4d413a
004D40E4 mov      eax, dword ptr [ebp + 0x674]
004D40EA test     eax, eax
004D40EC jne      0x4d40f8
004D40EE push     0x80004003
004D40F3 call     0x7dc720
004D40F8 mov      eax, dword ptr [ebp + 0x674]
004D40FE push     eax
004D40FF mov      ecx, dword ptr [eax]
004D4101 call     dword ptr [ecx + 0xb4]
004D4107 mov      ecx, dword ptr [ebp + 0x5d4]
004D410D push     0
004D410F push     -1
004D4111 push     ebp
004D4112 call     0x6ea870
004D4117 mov      eax, dword ptr [ebp + 0x674]
004D411D test     eax, eax
004D411F jne      0x4d412b
004D4121 push     0x80004003
004D4126 call     0x7dc720
004D412B mov      eax, dword ptr [ebp + 0x674]
004D4131 push     eax
004D4132 mov      edx, dword ptr [eax]
004D4134 call     dword ptr [edx + 0xb8]
004D413A mov      eax, dword ptr [ebp]
004D413D push     1
004D413F push     0
004D4141 mov      ecx, ebp
004D4143 call     dword ptr [eax + 0x480]
004D4149 mov      edx, dword ptr [ebp]
004D414C push     0
004D414E mov      ecx, ebp
004D4150 call     dword ptr [edx + 0x3c8]
004D4156 mov      ecx, dword ptr [ebp + 0x21c]
004D415C call     0x50b730
004D4161 test     al, al
004D4163 jne      0x4d41d6
004D4165 mov      eax, dword ptr [ebp]
004D4168 push     0
004D416A push     0xb
004D416C mov      ecx, ebp
004D416E call     dword ptr [eax + 0x1e8]
004D4174 mov      eax, dword ptr [0xa8b238]
004D4179 test     eax, eax
004D417B je       0x4d41e5
004D417D lea      ecx, [esp + 0x28]
004D4181 push     ebp
004D4182 push     ecx
004D4183 mov      ecx, dword ptr [ebp + 0x21c]
004D4189 call     0x500200
004D418E mov      eax, dword ptr [eax]
004D4190 cmp      ax, word ptr [0x8b3d88]
004D4197 mov      dword ptr [esp + 0x14], eax
004D419B jne      0x4d41ab
004D419D mov      dx, word ptr [esp + 0x16]
004D41A2 cmp      dx, word ptr [0x8b3d8a]
004D41A9 je       0x4d41e5
004D41AB mov      esi, dword ptr [ebp]
004D41AE lea      eax, [esp + 0x14]
004D41B2 push     1
004D41B4 push     eax
004D41B5 mov      ecx, 0x87f7e8
004D41BA call     0x5657a0
004D41BF push     eax
004D41C0 mov      ecx, ebp
004D41C2 call     dword ptr [esi + 0x480]
004D41C8 pop      esi
004D41C9 pop      ebp
004D41CA xor      al, al
004D41CC pop      ebx
004D41CD add      esp, 0x1f9c
004D41D3 ret      0xc
004D41D6 mov      edx, dword ptr [ebp]
004D41D9 push     0
004D41DB push     5
004D41DD mov      ecx, ebp
004D41DF call     dword ptr [edx + 0x1e8]
004D41E5 pop      esi
004D41E6 pop      ebp
004D41E7 xor      al, al
004D41E9 pop      ebx
004D41EA add      esp, 0x1f9c
004D41F0 ret      0xc
004D41F3 nop      
004D41F4 nop      
004D41F5 nop      
004D41F6 nop      
004D41F7 nop      
004D41F8 nop      
004D41F9 nop      
004D41FA nop      
004D41FB nop      
004D41FC nop      
004D41FD nop      
004D41FE nop      
004D41FF nop      