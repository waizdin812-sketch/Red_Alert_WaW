0056DC20 sub      esp, 0x1dc
0056DC26 push     ebx
0056DC27 mov      ebx, ecx
0056DC29 mov      ecx, dword ptr [esp + 0x1e8]
0056DC30 push     ebp
0056DC31 push     esi
0056DC32 push     edi
0056DC33 movsx    edx, word ptr [ecx]
0056DC36 movsx    eax, word ptr [ecx + 2]
0056DC3A mov      edi, dword ptr [esp + 0x1fc]
0056DC41 xor      esi, esi
0056DC43 cmp      edi, 0xffff
0056DC49 mov      dword ptr [esp + 0x24], ebx
0056DC4D mov      dword ptr [esp + 0x18], esi
0056DC51 mov      dword ptr [esp + 0x38], edx
0056DC55 mov      dword ptr [esp + 0x28], eax
0056DC59 mov      byte ptr [esp + 0x17], 0
0056DC5E jne      0x56dc6b
0056DC60 mov      dword ptr [esp + 0x1fc], 0xffffffff
0056DC6B shl      eax, 9
0056DC6E add      eax, edx
0056DC70 mov      edx, dword ptr [0x87f924]
0056DC76 js       0x56dc86
0056DC78 cmp      eax, 0x40000
0056DC7D jge      0x56dc86
0056DC7F mov      eax, dword ptr [edx + eax*4]
0056DC82 cmp      eax, esi
0056DC84 jne      0x56dc92
0056DC86 mov      eax, dword ptr [ecx]
0056DC88 mov      dword ptr [0xba7168], eax
0056DC8D mov      eax, 0xba7144
0056DC92 movsx    eax, byte ptr [eax + 0x11b]
0056DC99 mov      dword ptr [esp + 0x30], eax
0056DC9D mov      al, byte ptr [esp + 0x204]
0056DCA4 test     al, al
0056DCA6 je       0x56dce1
0056DCA8 movsx    eax, word ptr [ecx + 2]
0056DCAC movsx    edi, word ptr [ecx]
0056DCAF shl      eax, 9
0056DCB2 add      eax, edi
0056DCB4 js       0x56dcc4
0056DCB6 cmp      eax, 0x40000
0056DCBB jge      0x56dcc4
0056DCBD mov      eax, dword ptr [edx + eax*4]
0056DCC0 cmp      eax, esi
0056DCC2 jne      0x56dcd1
0056DCC4 mov      ecx, dword ptr [ecx]
0056DCC6 mov      eax, 0xba7144
0056DCCB mov      dword ptr [0xba7168], ecx
0056DCD1 mov      ecx, dword ptr [eax + 0x140]
0056DCD7 test     ch, 1
0056DCDA je       0x56dce1
0056DCDC add      dword ptr [esp + 0x30], 4
0056DCE1 mov      edx, dword ptr [ebx + 0xf8]
0056DCE7 mov      eax, dword ptr [ebx + 0xf4]
0056DCED add      eax, edx
0056DCEF cmp      eax, 0x20
0056DCF2 jle      0x56dcf9
0056DCF4 mov      eax, 0x20
0056DCF9 cmp      eax, esi
0056DCFB mov      dword ptr [esp + 0x2c], eax
0056DCFF mov      dword ptr [esp + 0x1c], esi
0056DD03 jle      0x56e79a
0056DD09 mov      ebp, dword ptr [esp + 0x1c]
0056DD0D mov      edi, ebp
0056DD0F neg      edi
0056DD11 cmp      edi, ebp
0056DD13 jg       0x56e155
0056DD19 mov      ecx, dword ptr [esp + 0x18]
0056DD1D lea      edx, [esp + ecx*4 + 0xcc]
0056DD24 mov      dword ptr [esp + 0x3c], edx
0056DD28 mov      al, byte ptr [esp + 0x224]
0056DD2F test     al, al
0056DD31 jne      0x56df2a
0056DD37 mov      eax, dword ptr [esp + 0x38]
0056DD3B lea      edx, [eax + edi]
0056DD3E mov      eax, dword ptr [esp + 0x28]
0056DD42 sub      eax, ebp
0056DD44 mov      word ptr [esp + 0x40], dx
0056DD49 movsx    ecx, ax
0056DD4C mov      word ptr [esp + 0x42], ax
0056DD51 mov      esi, dword ptr [esp + 0x40]
0056DD55 movsx    edx, dx
0056DD58 mov      eax, ecx
0056DD5A mov      dword ptr [esp + 0x10], esi
0056DD5E shl      eax, 9
0056DD61 add      eax, edx
0056DD63 js       0x56dd86
0056DD65 cmp      eax, 0x40000
0056DD6A jge      0x56dd86
0056DD6C mov      ebp, dword ptr [0x87f924]
0056DD72 mov      eax, dword ptr [ebp + eax*4]
0056DD76 test     eax, eax
0056DD78 je       0x56dd82
0056DD7A mov      ebp, dword ptr [esp + 0x1c]
0056DD7E mov      esi, eax
0056DD80 jmp      0x56dd91
0056DD82 mov      ebp, dword ptr [esp + 0x1c]
0056DD86 mov      dword ptr [0xba7168], esi
0056DD8C mov      esi, 0xba7144
0056DD91 mov      dword ptr [esp + 0xa4], ecx
0056DD98 mov      ecx, dword ptr [esp + 0x208]
0056DD9F mov      dword ptr [esp + 0xa0], edx
0056DDA6 mov      edx, dword ptr [esp + 0x20c]
0056DDAD mov      dword ptr [esp + 0xa8], ecx
0056DDB4 push     1
0056DDB6 push     esi
0056DDB7 mov      ecx, ebx
0056DDB9 mov      dword ptr [esp + 0xb4], edx
0056DDC0 call     0x578540
0056DDC5 test     al, al
0056DDC7 je       0x56df2a
0056DDCD mov      eax, dword ptr [esp + 0x210]
0056DDD4 mov      ecx, dword ptr [esp + 0x204]
0056DDDB mov      edx, dword ptr [esp + 0x200]
0056DDE2 push     eax
0056DDE3 mov      eax, dword ptr [esp + 0x200]
0056DDEA push     ecx
0056DDEB mov      ecx, dword ptr [esp + 0x200]
0056DDF2 push     -1
0056DDF4 push     edx
0056DDF5 mov      edx, dword ptr [esp + 0x21c]
0056DDFC push     eax
0056DDFD mov      eax, dword ptr [esp + 0x21c]
0056DE04 push     ecx
0056DE05 push     edx
0056DE06 lea      ecx, [esp + 0x2c]
0056DE0A push     eax
0056DE0B push     ecx
0056DE0C mov      ecx, ebx
0056DE0E call     0x56e7c0
0056DE13 test     al, al
0056DE15 je       0x56df2a
0056DE1B mov      al, byte ptr [esp + 0x214]
0056DE22 test     al, al
0056DE24 je       0x56de52
0056DE26 mov      edx, dword ptr [esi + 0x140]
0056DE2C mov      eax, dword ptr [esp + 0x30]
0056DE30 movsx    ecx, byte ptr [esi + 0x11b]
0056DE37 shr      edx, 8
0056DE3A and      edx, 1
0056DE3D shl      edx, 2
0056DE40 sub      eax, edx
0056DE42 sub      eax, ecx
0056DE44 cdq      
0056DE45 xor      eax, edx
0056DE47 sub      eax, edx
0056DE49 cmp      eax, 2
0056DE4C jge      0x56df2a
0056DE52 mov      al, byte ptr [esp + 0x218]
0056DE59 test     al, al
0056DE5B je       0x56de6c
0056DE5D mov      ecx, esi
0056DE5F call     0x486ff0
0056DE64 test     al, al
0056DE66 je       0x56df2a
0056DE6C mov      al, byte ptr [esp + 0x21c]
0056DE73 test     al, al
0056DE75 jne      0x56de86
0056DE77 mov      eax, dword ptr [esi + 0x140]
0056DE7D test     ah, 1
0056DE80 jne      0x56df2a
0056DE86 mov      al, byte ptr [esp + 0x228]
0056DE8D test     al, al
0056DE8F je       0x56deaa
0056DE91 lea      edx, [esp + 0xa0]
0056DE98 push     -1
0056DE9A push     edx
0056DE9B mov      ecx, ebx
0056DE9D call     0x586780
0056DEA2 test     al, al
0056DEA4 je       0x56df2a
0056DEAA mov      ecx, dword ptr [esp + 0x3c]
0056DEAE mov      eax, dword ptr [esp + 0x10]
0056DEB2 mov      esi, dword ptr [esp + 0x18]
0056DEB6 mov      dword ptr [ecx], eax
0056DEB8 add      ecx, 4
0056DEBB mov      dword ptr [esp + 0x3c], ecx
0056DEBF mov      cl, byte ptr [esp + 0x204]
0056DEC6 inc      esi
0056DEC7 test     cl, cl
0056DEC9 mov      dword ptr [esp + 0x18], esi
0056DECD jne      0x56df25
0056DECF movsx    ecx, word ptr [esp + 0x12]
0056DED4 movsx    eax, ax
0056DED7 shl      eax, 8
0056DEDA add      eax, 0x80
0056DEDF lea      edx, [esp + 0x5c]
0056DEE3 shl      ecx, 8
0056DEE6 mov      dword ptr [esp + 0x5c], eax
0056DEEA add      ecx, 0x80
0056DEF0 lea      eax, [esp + 0xc0]
0056DEF7 mov      dword ptr [esp + 0x60], ecx
0056DEFB mov      ecx, dword ptr [0x887324]
0056DF01 push     edx
0056DF02 push     eax
0056DF03 mov      dword ptr [esp + 0x6c], 0
0056DF0B call     0x6d6410
0056DF10 mov      cx, word ptr [esp + 0x10]
0056DF15 cmp      cx, word ptr [eax]
0056DF18 jne      0x56df2a
0056DF1A mov      dx, word ptr [esp + 0x12]
0056DF1F cmp      dx, word ptr [eax + 2]
0056DF23 jne      0x56df2a
0056DF25 mov      byte ptr [esp + 0x17], 1
0056DF2A cmp      dword ptr [esp + 0x18], 0x18
0056DF2F je       0x56e5b3
0056DF35 mov      al, byte ptr [esp + 0x224]
0056DF3C test     al, al
0056DF3E je       0x56df4c
0056DF40 mov      eax, ebp
0056DF42 neg      eax
0056DF44 cmp      edi, eax
0056DF46 jle      0x56e141
0056DF4C mov      ecx, dword ptr [esp + 0x38]
0056DF50 mov      edx, dword ptr [esp + 0x28]
0056DF54 lea      eax, [ecx + edi]
0056DF57 lea      ecx, [edx + ebp]
0056DF5A mov      word ptr [esp + 0x4e], cx
0056DF5F mov      word ptr [esp + 0x4c], ax
0056DF64 mov      esi, dword ptr [esp + 0x4c]
0056DF68 movsx    ecx, cx
0056DF6B movsx    edx, ax
0056DF6E mov      eax, ecx
0056DF70 mov      dword ptr [esp + 0x10], esi
0056DF74 shl      eax, 9
0056DF77 add      eax, edx
0056DF79 js       0x56df9c
0056DF7B cmp      eax, 0x40000
0056DF80 jge      0x56df9c
0056DF82 mov      ebp, dword ptr [0x87f924]
0056DF88 mov      eax, dword ptr [ebp + eax*4]
0056DF8C test     eax, eax
0056DF8E je       0x56df98
0056DF90 mov      ebp, dword ptr [esp + 0x1c]
0056DF94 mov      esi, eax
0056DF96 jmp      0x56dfa7
0056DF98 mov      ebp, dword ptr [esp + 0x1c]
0056DF9C mov      dword ptr [0xba7168], esi
0056DFA2 mov      esi, 0xba7144
0056DFA7 mov      eax, dword ptr [esp + 0x208]
0056DFAE mov      dword ptr [esp + 0x94], ecx
0056DFB5 mov      ecx, dword ptr [esp + 0x20c]
0056DFBC push     1
0056DFBE mov      dword ptr [esp + 0xa0], ecx
0056DFC5 push     esi
0056DFC6 mov      ecx, ebx
0056DFC8 mov      dword ptr [esp + 0x98], edx
0056DFCF mov      dword ptr [esp + 0xa0], eax
0056DFD6 call     0x578540
0056DFDB test     al, al
0056DFDD je       0x56e141
0056DFE3 mov      edx, dword ptr [esp + 0x210]
0056DFEA mov      eax, dword ptr [esp + 0x204]
0056DFF1 mov      ecx, dword ptr [esp + 0x200]
0056DFF8 push     edx
0056DFF9 mov      edx, dword ptr [esp + 0x200]
0056E000 push     eax
0056E001 mov      eax, dword ptr [esp + 0x200]
0056E008 push     -1
0056E00A push     ecx
0056E00B mov      ecx, dword ptr [esp + 0x21c]
0056E012 push     edx
0056E013 mov      edx, dword ptr [esp + 0x21c]
0056E01A push     eax
0056E01B push     ecx
0056E01C lea      eax, [esp + 0x2c]
0056E020 push     edx
0056E021 push     eax
0056E022 mov      ecx, ebx
0056E024 call     0x56e7c0
0056E029 test     al, al
0056E02B je       0x56e141
0056E031 mov      al, byte ptr [esp + 0x214]
0056E038 test     al, al
0056E03A je       0x56e068
0056E03C mov      ecx, dword ptr [esi + 0x140]
0056E042 mov      eax, dword ptr [esp + 0x30]
0056E046 movsx    edx, byte ptr [esi + 0x11b]
0056E04D shr      ecx, 8
0056E050 and      ecx, 1
0056E053 shl      ecx, 2
0056E056 sub      eax, ecx
0056E058 sub      eax, edx
0056E05A cdq      
0056E05B xor      eax, edx
0056E05D sub      eax, edx
0056E05F cmp      eax, 2
0056E062 jge      0x56e141
0056E068 mov      al, byte ptr [esp + 0x218]
0056E06F test     al, al
0056E071 je       0x56e082
0056E073 mov      ecx, esi
0056E075 call     0x486ff0
0056E07A test     al, al
0056E07C je       0x56e141
0056E082 mov      al, byte ptr [esp + 0x21c]
0056E089 test     al, al
0056E08B jne      0x56e09c
0056E08D mov      eax, dword ptr [esi + 0x140]
0056E093 test     ah, 1
0056E096 jne      0x56e141
0056E09C mov      al, byte ptr [esp + 0x228]
0056E0A3 test     al, al
0056E0A5 je       0x56e0c0
0056E0A7 lea      eax, [esp + 0x90]
0056E0AE push     -1
0056E0B0 push     eax
0056E0B1 mov      ecx, ebx
0056E0B3 call     0x586780
0056E0B8 test     al, al
0056E0BA je       0x56e141
0056E0C0 mov      ecx, dword ptr [esp + 0x3c]
0056E0C4 mov      eax, dword ptr [esp + 0x10]
0056E0C8 mov      esi, dword ptr [esp + 0x18]
0056E0CC mov      dword ptr [ecx], eax
0056E0CE add      ecx, 4
0056E0D1 mov      dword ptr [esp + 0x3c], ecx
0056E0D5 mov      cl, byte ptr [esp + 0x204]
0056E0DC inc      esi
0056E0DD test     cl, cl
0056E0DF mov      dword ptr [esp + 0x18], esi
0056E0E3 jne      0x56e13c
0056E0E5 movsx    edx, word ptr [esp + 0x12]
0056E0EA movsx    ecx, ax
0056E0ED shl      ecx, 8
0056E0F0 add      ecx, 0x80
0056E0F6 lea      eax, [esp + 0x68]
0056E0FA mov      dword ptr [esp + 0x68], ecx
0056E0FE lea      ecx, [esp + 0xc8]
0056E105 shl      edx, 8
0056E108 push     eax
0056E109 add      edx, 0x80
0056E10F push     ecx
0056E110 mov      ecx, dword ptr [0x887324]
0056E116 mov      dword ptr [esp + 0x74], edx
0056E11A mov      dword ptr [esp + 0x78], 0
0056E122 call     0x6d6410
0056E127 mov      dx, word ptr [esp + 0x10]
0056E12C cmp      dx, word ptr [eax]
0056E12F jne      0x56e141
0056E131 mov      cx, word ptr [esp + 0x12]
0056E136 cmp      cx, word ptr [eax + 2]
0056E13A jne      0x56e141
0056E13C mov      byte ptr [esp + 0x17], 1
0056E141 cmp      dword ptr [esp + 0x18], 0x18
0056E146 je       0x56e5b3
0056E14C inc      edi
0056E14D cmp      edi, ebp
0056E14F jle      0x56dd28
0056E155 cmp      dword ptr [esp + 0x18], 0x18
0056E15A je       0x56e5b3
0056E160 mov      edi, 1
0056E165 lea      eax, [ebp - 1]
0056E168 sub      edi, ebp
0056E16A cmp      edi, eax
0056E16C jg       0x56e58f
0056E172 mov      edx, dword ptr [esp + 0x18]
0056E176 lea      ebp, [esp + edx*4 + 0xcc]
0056E17D mov      al, byte ptr [esp + 0x224]
0056E184 test     al, al
0056E186 jne      0x56e383
0056E18C mov      eax, dword ptr [esp + 0x38]
0056E190 mov      ecx, dword ptr [esp + 0x1c]
0056E194 sub      eax, ecx
0056E196 mov      ecx, dword ptr [esp + 0x28]
0056E19A add      ecx, edi
0056E19C mov      word ptr [esp + 0x34], ax
0056E1A1 mov      word ptr [esp + 0x36], cx
0056E1A6 mov      esi, dword ptr [esp + 0x34]
0056E1AA movsx    ecx, cx
0056E1AD movsx    edx, ax
0056E1B0 mov      eax, ecx
0056E1B2 mov      dword ptr [esp + 0x10], esi
0056E1B6 shl      eax, 9
0056E1B9 add      eax, edx
0056E1BB js       0x56e1dd
0056E1BD cmp      eax, 0x40000
0056E1C2 jge      0x56e1dd
0056E1C4 mov      ebx, dword ptr [0x87f924]
0056E1CA mov      eax, dword ptr [ebx + eax*4]
0056E1CD test     eax, eax
0056E1CF je       0x56e1d9
0056E1D1 mov      ebx, dword ptr [esp + 0x24]
0056E1D5 mov      esi, eax
0056E1D7 jmp      0x56e1e8
0056E1D9 mov      ebx, dword ptr [esp + 0x24]
0056E1DD mov      dword ptr [0xba7168], esi
0056E1E3 mov      esi, 0xba7144
0056E1E8 mov      eax, dword ptr [esp + 0x20c]
0056E1EF mov      dword ptr [esp + 0xb0], edx
0056E1F6 mov      edx, dword ptr [esp + 0x208]