
gamemd_359.exe:     file format pei-i386


Disassembly of section .text:

005b40b0 <.text+0x1b30b0>:
  5b40b0:	81 ec 80 01 00 00    	sub    esp,0x180
  5b40b6:	53                   	push   ebx
  5b40b7:	55                   	push   ebp
  5b40b8:	56                   	push   esi
  5b40b9:	8b e9                	mov    ebp,ecx
  5b40bb:	57                   	push   edi
  5b40bc:	8b fd                	mov    edi,ebp
  5b40be:	83 c9 ff             	or     ecx,0xffffffff
  5b40c1:	33 c0                	xor    eax,eax
  5b40c3:	f2 ae                	repnz scas al,BYTE PTR es:[edi]
  5b40c5:	f7 d1                	not    ecx
  5b40c7:	88 54 24 13          	mov    BYTE PTR [esp+0x13],dl
  5b40cb:	2b f9                	sub    edi,ecx
  5b40cd:	8d 94 24 8c 00 00 00 	lea    edx,[esp+0x8c]
  5b40d4:	8b c1                	mov    eax,ecx
  5b40d6:	8b f7                	mov    esi,edi
  5b40d8:	8b fa                	mov    edi,edx
  5b40da:	c1 e9 02             	shr    ecx,0x2
  5b40dd:	f3 a5                	rep movs DWORD PTR es:[edi],DWORD PTR ds:[esi]
  5b40df:	8b c8                	mov    ecx,eax
  5b40e1:	83 e1 03             	and    ecx,0x3
  5b40e4:	f3 a4                	rep movs BYTE PTR es:[edi],BYTE PTR ds:[esi]
  5b40e6:	8d 8c 24 8c 00 00 00 	lea    ecx,[esp+0x8c]
  5b40ed:	51                   	push   ecx
  5b40ee:	e8 d1 8e 22 00       	call   0x7dcfc4
  5b40f3:	8d bc 24 90 00 00 00 	lea    edi,[esp+0x90]
  5b40fa:	83 c9 ff             	or     ecx,0xffffffff
  5b40fd:	33 c0                	xor    eax,eax
  5b40ff:	83 c4 04             	add    esp,0x4
  5b4102:	33 db                	xor    ebx,ebx
  5b4104:	8d 94 24 8c 00 00 00 	lea    edx,[esp+0x8c]
  5b410b:	f2 ae                	repnz scas al,BYTE PTR es:[edi]
  5b410d:	f7 d1                	not    ecx
  5b410f:	49                   	dec    ecx
  5b4110:	89 5c 24 14          	mov    DWORD PTR [esp+0x14],ebx
  5b4114:	51                   	push   ecx
  5b4115:	52                   	push   edx
  5b4116:	8d 4c 24 1c          	lea    ecx,[esp+0x1c]
  5b411a:	89 5c 24 20          	mov    DWORD PTR [esp+0x20],ebx
  5b411e:	89 5c 24 24          	mov    DWORD PTR [esp+0x24],ebx
  5b4122:	e8 b9 dc ee ff       	call   0x4a1de0
  5b4127:	8b f8                	mov    edi,eax
  5b4129:	a1 0c f0 ab 00       	mov    eax,ds:0xabf00c
  5b412e:	3b c3                	cmp    eax,ebx
  5b4130:	74 1b                	je     0x5b414d
  5b4132:	8b 48 08             	mov    ecx,DWORD PTR [eax+0x8]
  5b4135:	3b cf                	cmp    ecx,edi
  5b4137:	75 07                	jne    0x5b4140
  5b4139:	39 58 0c             	cmp    DWORD PTR [eax+0xc],ebx
  5b413c:	75 5d                	jne    0x5b419b
  5b413e:	3b cf                	cmp    ecx,edi
  5b4140:	7d 05                	jge    0x5b4147
  5b4142:	8b 40 04             	mov    eax,DWORD PTR [eax+0x4]
  5b4145:	eb 02                	jmp    0x5b4149
  5b4147:	8b 00                	mov    eax,DWORD PTR [eax]
  5b4149:	3b c3                	cmp    eax,ebx
  5b414b:	75 e5                	jne    0x5b4132
  5b414d:	55                   	push   ebp
  5b414e:	8d 4c 24 24          	lea    ecx,[esp+0x24]
  5b4152:	e8 99 f8 eb ff       	call   0x4739f0
  5b4157:	8d 4c 24 20          	lea    ecx,[esp+0x20]
  5b415b:	53                   	push   ebx
  5b415c:	e8 ef fa eb ff       	call   0x473c50
  5b4161:	84 c0                	test   al,al
  5b4163:	75 48                	jne    0x5b41ad
  5b4165:	8d 4c 24 78          	lea    ecx,[esp+0x78]
  5b4169:	c7 44 24 20 b0 16 7e 	mov    DWORD PTR [esp+0x20],0x7e16b0
  5b4170:	00 
  5b4171:	89 9c 24 84 00 00 00 	mov    DWORD PTR [esp+0x84],ebx
  5b4178:	e8 d3 6c e8 ff       	call   0x43ae50
  5b417d:	8d 4c 24 20          	lea    ecx,[esp+0x20]
  5b4181:	c7 44 24 20 68 16 7e 	mov    DWORD PTR [esp+0x20],0x7e1668
  5b4188:	00 
  5b4189:	e8 f2 d9 e7 ff       	call   0x431b80
  5b418e:	33 c0                	xor    eax,eax
  5b4190:	5f                   	pop    edi
  5b4191:	5e                   	pop    esi
  5b4192:	5d                   	pop    ebp
  5b4193:	5b                   	pop    ebx
  5b4194:	81 c4 80 01 00 00    	add    esp,0x180
  5b419a:	c3                   	ret
  5b419b:	3b c3                	cmp    eax,ebx
  5b419d:	74 ae                	je     0x5b414d
  5b419f:	8b 40 0c             	mov    eax,DWORD PTR [eax+0xc]
  5b41a2:	5f                   	pop    edi
  5b41a3:	5e                   	pop    esi
  5b41a4:	5d                   	pop    ebp
  5b41a5:	5b                   	pop    ebx
  5b41a6:	81 c4 80 01 00 00    	add    esp,0x180
  5b41ac:	c3                   	ret
  5b41ad:	6a 10                	push   0x10
  5b41af:	e8 63 4c 21 00       	call   0x7c8e17
  5b41b4:	8b f0                	mov    esi,eax
  5b41b6:	83 c4 04             	add    esp,0x4
  5b41b9:	89 7e 08             	mov    DWORD PTR [esi+0x8],edi
  5b41bc:	8b 15 0c f0 ab 00    	mov    edx,DWORD PTR ds:0xabf00c
  5b41c2:	3b d3                	cmp    edx,ebx
  5b41c4:	75 0d                	jne    0x5b41d3
  5b41c6:	89 35 0c f0 ab 00    	mov    DWORD PTR ds:0xabf00c,esi
  5b41cc:	89 1e                	mov    DWORD PTR [esi],ebx
  5b41ce:	89 5e 04             	mov    DWORD PTR [esi+0x4],ebx
  5b41d1:	eb 0f                	jmp    0x5b41e2
  5b41d3:	39 7a 08             	cmp    DWORD PTR [edx+0x8],edi
  5b41d6:	7d 03                	jge    0x5b41db
  5b41d8:	83 c2 04             	add    edx,0x4
  5b41db:	8b ce                	mov    ecx,esi
  5b41dd:	e8 0e fe ff ff       	call   0x5b3ff0
  5b41e2:	38 5c 24 13          	cmp    BYTE PTR [esp+0x13],bl
  5b41e6:	75 26                	jne    0x5b420e
  5b41e8:	8d 84 24 8c 00 00 00 	lea    eax,[esp+0x8c]
  5b41ef:	68 4c 83 81 00       	push   0x81834c
  5b41f4:	50                   	push   eax
  5b41f5:	e8 b6 62 21 00       	call   0x7ca4b0
  5b41fa:	83 c4 08             	add    esp,0x8
  5b41fd:	85 c0                	test   eax,eax
  5b41ff:	75 0d                	jne    0x5b420e
  5b4201:	8d 4c 24 20          	lea    ecx,[esp+0x20]
  5b4205:	e8 86 f6 ee ff       	call   0x4a3890
  5b420a:	8b f8                	mov    edi,eax
  5b420c:	eb 1c                	jmp    0x5b422a
  5b420e:	6a 24                	push   0x24
  5b4210:	e8 02 4c 21 00       	call   0x7c8e17
  5b4215:	83 c4 04             	add    esp,0x4
  5b4218:	3b c3                	cmp    eax,ebx
  5b421a:	74 0c                	je     0x5b4228
  5b421c:	55                   	push   ebp
  5b421d:	8b c8                	mov    ecx,eax
  5b421f:	e8 0c a2 0e 00       	call   0x69e430
  5b4224:	8b f8                	mov    edi,eax
  5b4226:	eb 02                	jmp    0x5b422a
  5b4228:	33 ff                	xor    edi,edi
  5b422a:	89 7e 0c             	mov    DWORD PTR [esi+0xc],edi
  5b422d:	8d 4c 24 78          	lea    ecx,[esp+0x78]
  5b4231:	c7 44 24 20 b0 16 7e 	mov    DWORD PTR [esp+0x20],0x7e16b0
  5b4238:	00 
  5b4239:	89 9c 24 84 00 00 00 	mov    DWORD PTR [esp+0x84],ebx
  5b4240:	e8 0b 6c e8 ff       	call   0x43ae50
  5b4245:	8d 4c 24 20          	lea    ecx,[esp+0x20]
  5b4249:	c7 44 24 20 68 16 7e 	mov    DWORD PTR [esp+0x20],0x7e1668
  5b4250:	00 
  5b4251:	e8 2a d9 e7 ff       	call   0x431b80
  5b4256:	8b c7                	mov    eax,edi
  5b4258:	5f                   	pop    edi
  5b4259:	5e                   	pop    esi
  5b425a:	5d                   	pop    ebp
  5b425b:	5b                   	pop    ebx
  5b425c:	81 c4 80 01 00 00    	add    esp,0x180
  5b4262:	c3                   	ret
  5b4263:	90                   	nop
  5b4264:	90                   	nop
  5b4265:	90                   	nop
  5b4266:	90                   	nop
  5b4267:	90                   	nop
  5b4268:	90                   	nop
  5b4269:	90                   	nop
  5b426a:	90                   	nop
  5b426b:	90                   	nop
  5b426c:	90                   	nop
  5b426d:	90                   	nop
  5b426e:	90                   	nop
  5b426f:	90                   	nop
  5b4270:	81 ec 10 01 00 00    	sub    esp,0x110
  5b4276:	56                   	push   esi
  5b4277:	57                   	push   edi
  5b4278:	8b f9                	mov    edi,ecx
  5b427a:	83 c9 ff             	or     ecx,0xffffffff
  5b427d:	33 c0                	xor    eax,eax
  5b427f:	8d 54 24 14          	lea    edx,[esp+0x14]
  5b4283:	f2 ae                	repnz scas al,BYTE PTR es:[edi]
  5b4285:	f7 d1                	not    ecx
  5b4287:	2b f9                	sub    edi,ecx
  5b4289:	8b c1                	mov    eax,ecx
  5b428b:	8b f7                	mov    esi,edi
  5b428d:	8b fa                	mov    edi,edx
  5b428f:	c1 e9 02             	shr    ecx,0x2
  5b4292:	f3 a5                	rep movs DWORD PTR es:[edi],DWORD PTR ds:[esi]
  5b4294:	8b c8                	mov    ecx,eax
  5b4296:	83 e1 03             	and    ecx,0x3
  5b4299:	f3 a4                	rep movs BYTE PTR es:[edi],BYTE PTR ds:[esi]
  5b429b:	8d 4c 24 14          	lea    ecx,[esp+0x14]
  5b429f:	51                   	push   ecx
  5b42a0:	e8 1f 8d 22 00       	call   0x7dcfc4
  5b42a5:	8d 7c 24 18          	lea    edi,[esp+0x18]
  5b42a9:	83 c9 ff             	or     ecx,0xffffffff
  5b42ac:	33 c0                	xor    eax,eax
  5b42ae:	83 c4 04             	add    esp,0x4
  5b42b1:	33 f6                	xor    esi,esi
  5b42b3:	8d 54 24 14          	lea    edx,[esp+0x14]
  5b42b7:	f2 ae                	repnz scas al,BYTE PTR es:[edi]
  5b42b9:	f7 d1                	not    ecx
  5b42bb:	49                   	dec    ecx
  5b42bc:	89 74 24 08          	mov    DWORD PTR [esp+0x8],esi
  5b42c0:	51                   	push   ecx
  5b42c1:	52                   	push   edx
  5b42c2:	8d 4c 24 10          	lea    ecx,[esp+0x10]
  5b42c6:	89 74 24 14          	mov    DWORD PTR [esp+0x14],esi
  5b42ca:	89 74 24 18          	mov    DWORD PTR [esp+0x18],esi
  5b42ce:	e8 0d db ee ff       	call   0x4a1de0
  5b42d3:	8b 0d 0c f0 ab 00    	mov    ecx,DWORD PTR ds:0xabf00c
  5b42d9:	3b ce                	cmp    ecx,esi
  5b42db:	74 27                	je     0x5b4304
  5b42dd:	8b 51 08             	mov    edx,DWORD PTR [ecx+0x8]
  5b42e0:	3b d0                	cmp    edx,eax
  5b42e2:	75 07                	jne    0x5b42eb
  5b42e4:	39 71 0c             	cmp    DWORD PTR [ecx+0xc],esi
  5b42e7:	75 18                	jne    0x5b4301
  5b42e9:	3b d0                	cmp    edx,eax
  5b42eb:	7d 05                	jge    0x5b42f2
  5b42ed:	8b 49 04             	mov    ecx,DWORD PTR [ecx+0x4]
  5b42f0:	eb 02                	jmp    0x5b42f4
  5b42f2:	8b 09                	mov    ecx,DWORD PTR [ecx]
  5b42f4:	3b ce                	cmp    ecx,esi
  5b42f6:	75 e5                	jne    0x5b42dd
  5b42f8:	5f                   	pop    edi
  5b42f9:	5e                   	pop    esi
  5b42fa:	81 c4 10 01 00 00    	add    esp,0x110
  5b4300:	c3                   	ret
  5b4301:	89 71 0c             	mov    DWORD PTR [ecx+0xc],esi
  5b4304:	5f                   	pop    edi
  5b4305:	5e                   	pop    esi
  5b4306:	81 c4 10 01 00 00    	add    esp,0x110
  5b430c:	c3                   	ret
  5b430d:	90                   	nop
  5b430e:	90                   	nop
  5b430f:	90                   	nop
  5b4310:	a1 0c f0 ab 00       	mov    eax,ds:0xabf00c
  5b4315:	56                   	push   esi
  5b4316:	85 c0                	test   eax,eax
  5b4318:	8b f0                	mov    esi,eax
  5b431a:	74 22                	je     0x5b433e
  5b431c:	8b 00                	mov    eax,DWORD PTR [eax]
  5b431e:	85 c0                	test   eax,eax
  5b4320:	74 07                	je     0x5b4329
  5b4322:	8b c8                	mov    ecx,eax
  5b4324:	e8 57 fd ff ff       	call   0x5b4080
  5b4329:	8b 4e 04             	mov    ecx,DWORD PTR [esi+0x4]
  5b432c:	85 c9                	test   ecx,ecx
  5b432e:	74 05                	je     0x5b4335
  5b4330:	e8 4b fd ff ff       	call   0x5b4080
  5b4335:	56                   	push   esi
  5b4336:	e8 02 48 21 00       	call   0x7c8b3d
  5b433b:	83 c4 04             	add    esp,0x4
  5b433e:	c7 05 0c f0 ab 00 00 	mov    DWORD PTR ds:0xabf00c,0x0
  5b4345:	00 00 00 
  5b4348:	5e                   	pop    esi
  5b4349:	c3                   	ret
  5b434a:	90                   	nop
  5b434b:	90                   	nop
  5b434c:	90                   	nop
  5b434d:	90                   	nop
  5b434e:	90                   	nop
  5b434f:	90                   	nop
  5b4350:	81 ec 04 03 00 00    	sub    esp,0x304
  5b4356:	56                   	push   esi
  5b4357:	8b 35 e0 ef ab 00    	mov    esi,DWORD PTR ds:0xabefe0
  5b435d:	57                   	push   edi
  5b435e:	8b f9                	mov    edi,ecx
  5b4360:	85 f6                	test   esi,esi
  5b4362:	74 6b                	je     0x5b43cf
  5b4364:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  5b4367:	85 c0                	test   eax,eax
  5b4369:	74 64                	je     0x5b43cf
  5b436b:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  5b436e:	85 c0                	test   eax,eax
  5b4370:	74 5d                	je     0x5b43cf
  5b4372:	8b 56 0c             	mov    edx,DWORD PTR [esi+0xc]
  5b4375:	8d 84 24 08 01 00 00 	lea    eax,[esp+0x108]
  5b437c:	8d 4c 24 08          	lea    ecx,[esp+0x8]
  5b4380:	50                   	push   eax
  5b4381:	51                   	push   ecx
  5b4382:	6a 00                	push   0x0
  5b4384:	6a 00                	push   0x0
  5b4386:	52                   	push   edx
  5b4387:	e8 e7 72 21 00       	call   0x7cb673
  5b438c:	8d 84 24 1c 01 00 00 	lea    eax,[esp+0x11c]
  5b4393:	8d 4c 24 1c          	lea    ecx,[esp+0x1c]
  5b4397:	50                   	push   eax
  5b4398:	51                   	push   ecx
  5b4399:	6a 00                	push   0x0
  5b439b:	8d 94 24 28 02 00 00 	lea    edx,[esp+0x228]
  5b43a2:	6a 00                	push   0x0
  5b43a4:	52                   	push   edx
  5b43a5:	e8 46 5c 21 00       	call   0x7c9ff0
  5b43aa:	8d 84 24 30 02 00 00 	lea    eax,[esp+0x230]
  5b43b1:	57                   	push   edi
  5b43b2:	50                   	push   eax
  5b43b3:	e8 68 49 21 00       	call   0x7c8d20
  5b43b8:	83 c4 30             	add    esp,0x30
  5b43bb:	85 c0                	test   eax,eax
  5b43bd:	74 05                	je     0x5b43c4
  5b43bf:	8b 76 04             	mov    esi,DWORD PTR [esi+0x4]
  5b43c2:	eb 9c                	jmp    0x5b4360
  5b43c4:	8b c6                	mov    eax,esi
  5b43c6:	5f                   	pop    edi
  5b43c7:	5e                   	pop    esi
  5b43c8:	81 c4 04 03 00 00    	add    esp,0x304
  5b43ce:	c3                   	ret
  5b43cf:	5f                   	pop    edi
  5b43d0:	33 c0                	xor    eax,eax
  5b43d2:	5e                   	pop    esi
  5b43d3:	81 c4 04 03 00 00    	add    esp,0x304
  5b43d9:	c3                   	ret
  5b43da:	90                   	nop
  5b43db:	90                   	nop
  5b43dc:	90                   	nop
  5b43dd:	90                   	nop
  5b43de:	90                   	nop
  5b43df:	90                   	nop
  5b43e0:	b0 01                	mov    al,0x1
  5b43e2:	c3                   	ret
  5b43e3:	90                   	nop
  5b43e4:	90                   	nop
  5b43e5:	90                   	nop
  5b43e6:	90                   	nop
  5b43e7:	90                   	nop
  5b43e8:	90                   	nop
  5b43e9:	90                   	nop
  5b43ea:	90                   	nop
  5b43eb:	90                   	nop
  5b43ec:	90                   	nop
  5b43ed:	90                   	nop
  5b43ee:	90                   	nop
  5b43ef:	90                   	nop
  5b43f0:	b0 01                	mov    al,0x1
  5b43f2:	c2 04 00             	ret    0x4
  5b43f5:	90                   	nop
  5b43f6:	90                   	nop
  5b43f7:	90                   	nop
  5b43f8:	90                   	nop
  5b43f9:	90                   	nop
  5b43fa:	90                   	nop
  5b43fb:	90                   	nop
  5b43fc:	90                   	nop
  5b43fd:	90                   	nop
  5b43fe:	90                   	nop
  5b43ff:	90                   	nop
  5b4400:	53                   	push   ebx
  5b4401:	56                   	push   esi
  5b4402:	8b f1                	mov    esi,ecx
  5b4404:	33 db                	xor    ebx,ebx
  5b4406:	8b 46 24             	mov    eax,DWORD PTR [esi+0x24]
  5b4409:	3b c3                	cmp    eax,ebx
  5b440b:	74 0e                	je     0x5b441b
  5b440d:	38 5e 12             	cmp    BYTE PTR [esi+0x12],bl
  5b4410:	74 09                	je     0x5b441b
  5b4412:	50                   	push   eax
  5b4413:	e8 25 47 21 00       	call   0x7c8b3d
  5b4418:	83 c4 04             	add    esp,0x4
  5b441b:	89 5e 24             	mov    DWORD PTR [esi+0x24],ebx
  5b441e:	88 5e 12             	mov    BYTE PTR [esi+0x12],bl
  5b4421:	5e                   	pop    esi
  5b4422:	5b                   	pop    ebx
  5b4423:	c3                   	ret
  5b4424:	90                   	nop
  5b4425:	90                   	nop
  5b4426:	90                   	nop
  5b4427:	90                   	nop
  5b4428:	90                   	nop
  5b4429:	90                   	nop
  5b442a:	90                   	nop
  5b442b:	90                   	nop
  5b442c:	90                   	nop
  5b442d:	90                   	nop
  5b442e:	90                   	nop
  5b442f:	90                   	nop
  5b4430:	81 ec 18 01 00 00    	sub    esp,0x118
  5b4436:	53                   	push   ebx
  5b4437:	33 db                	xor    ebx,ebx
  5b4439:	55                   	push   ebp
  5b443a:	56                   	push   esi
  5b443b:	3b cb                	cmp    ecx,ebx
  5b443d:	57                   	push   edi
  5b443e:	89 54 24 10          	mov    DWORD PTR [esp+0x10],edx
  5b4442:	0f 84 35 01 00 00    	je     0x5b457d
  5b4448:	8b f9                	mov    edi,ecx
  5b444a:	83 c9 ff             	or     ecx,0xffffffff
  5b444d:	33 c0                	xor    eax,eax
  5b444f:	8d 54 24 24          	lea    edx,[esp+0x24]
  5b4453:	f2 ae                	repnz scas al,BYTE PTR es:[edi]
  5b4455:	f7 d1                	not    ecx
  5b4457:	2b f9                	sub    edi,ecx
  5b4459:	8b c1                	mov    eax,ecx
  5b445b:	8b f7                	mov    esi,edi
  5b445d:	8b fa                	mov    edi,edx
  5b445f:	c1 e9 02             	shr    ecx,0x2
  5b4462:	f3 a5                	rep movs DWORD PTR es:[edi],DWORD PTR ds:[esi]
  5b4464:	8b c8                	mov    ecx,eax
  5b4466:	83 e1 03             	and    ecx,0x3
  5b4469:	f3 a4                	rep movs BYTE PTR es:[edi],BYTE PTR ds:[esi]
  5b446b:	8d 4c 24 24          	lea    ecx,[esp+0x24]
  5b446f:	51                   	push   ecx
  5b4470:	e8 4f 8b 22 00       	call   0x7dcfc4
  5b4475:	8d 7c 24 28          	lea    edi,[esp+0x28]
  5b4479:	83 c9 ff             	or     ecx,0xffffffff
  5b447c:	33 c0                	xor    eax,eax
  5b447e:	83 c4 04             	add    esp,0x4
  5b4481:	f2 ae                	repnz scas al,BYTE PTR es:[edi]
  5b4483:	f7 d1                	not    ecx
  5b4485:	49                   	dec    ecx
  5b4486:	8d 54 24 24          	lea    edx,[esp+0x24]
  5b448a:	51                   	push   ecx
  5b448b:	52                   	push   edx
  5b448c:	8d 4c 24 20          	lea    ecx,[esp+0x20]
  5b4490:	89 5c 24 20          	mov    DWORD PTR [esp+0x20],ebx
  5b4494:	89 5c 24 24          	mov    DWORD PTR [esp+0x24],ebx
  5b4498:	89 5c 24 28          	mov    DWORD PTR [esp+0x28],ebx
  5b449c:	e8 3f d9 ee ff       	call   0x4a1de0
  5b44a1:	8b 2d e0 ef ab 00    	mov    ebp,DWORD PTR ds:0xabefe0
  5b44a7:	8b d8                	mov    ebx,eax
  5b44a9:	85 ed                	test   ebp,ebp
  5b44ab:	0f 84 cc 00 00 00    	je     0x5b457d
  5b44b1:	8b 45 04             	mov    eax,DWORD PTR [ebp+0x4]
  5b44b4:	85 c0                	test   eax,eax
  5b44b6:	89 44 24 14          	mov    DWORD PTR [esp+0x14],eax
  5b44ba:	0f 84 bd 00 00 00    	je     0x5b457d
  5b44c0:	8b 45 08             	mov    eax,DWORD PTR [ebp+0x8]
  5b44c3:	85 c0                	test   eax,eax
  5b44c5:	0f 84 b2 00 00 00    	je     0x5b457d
  5b44cb:	8b 4d 14             	mov    ecx,DWORD PTR [ebp+0x14]
  5b44ce:	8b 7d 20             	mov    edi,DWORD PTR [ebp+0x20]
  5b44d1:	85 c9                	test   ecx,ecx
  5b44d3:	7e 32                	jle    0x5b4507
  5b44d5:	8b c1                	mov    eax,ecx
  5b44d7:	99                   	cdq
  5b44d8:	2b c2                	sub    eax,edx
  5b44da:	d1 f8                	sar    eax,1
  5b44dc:	8d 14 40             	lea    edx,[eax+eax*2]
  5b44df:	8b 34 97             	mov    esi,DWORD PTR [edi+edx*4]
  5b44e2:	8d 14 97             	lea    edx,[edi+edx*4]
  5b44e5:	3b f3                	cmp    esi,ebx
  5b44e7:	7e 04                	jle    0x5b44ed
  5b44e9:	8b c8                	mov    ecx,eax
  5b44eb:	eb 0c                	jmp    0x5b44f9
  5b44ed:	74 14                	je     0x5b4503
  5b44ef:	8d 7a 0c             	lea    edi,[edx+0xc]
  5b44f2:	83 ca ff             	or     edx,0xffffffff
  5b44f5:	2b d0                	sub    edx,eax
  5b44f7:	03 ca                	add    ecx,edx
  5b44f9:	85 c9                	test   ecx,ecx
  5b44fb:	7f d8                	jg     0x5b44d5
  5b44fd:	8b 6c 24 14          	mov    ebp,DWORD PTR [esp+0x14]
  5b4501:	eb a6                	jmp    0x5b44a9
  5b4503:	85 d2                	test   edx,edx
  5b4505:	75 06                	jne    0x5b450d
  5b4507:	8b 6c 24 14          	mov    ebp,DWORD PTR [esp+0x14]
  5b450b:	eb 9c                	jmp    0x5b44a9
  5b450d:	8b 84 24 2c 01 00 00 	mov    eax,DWORD PTR [esp+0x12c]
  5b4514:	85 c0                	test   eax,eax
  5b4516:	74 02                	je     0x5b451a
  5b4518:	89 28                	mov    DWORD PTR [eax],ebp
  5b451a:	8b 84 24 34 01 00 00 	mov    eax,DWORD PTR [esp+0x134]
  5b4521:	85 c0                	test   eax,eax
  5b4523:	74 05                	je     0x5b452a
  5b4525:	8b 4a 08             	mov    ecx,DWORD PTR [edx+0x8]
  5b4528:	89 08                	mov    DWORD PTR [eax],ecx
  5b452a:	8b 74 24 10          	mov    esi,DWORD PTR [esp+0x10]
  5b452e:	85 f6                	test   esi,esi
  5b4530:	74 06                	je     0x5b4538
  5b4532:	c7 06 00 00 00 00    	mov    DWORD PTR [esi],0x0
  5b4538:	8b 8c 24 30 01 00 00 	mov    ecx,DWORD PTR [esp+0x130]
  5b453f:	85 c9                	test   ecx,ecx
  5b4541:	74 05                	je     0x5b4548
  5b4543:	8b 42 04             	mov    eax,DWORD PTR [edx+0x4]
  5b4546:	89 01                	mov    DWORD PTR [ecx],eax
  5b4548:	85 f6                	test   esi,esi
  5b454a:	74 0e                	je     0x5b455a
  5b454c:	8b 45 24             	mov    eax,DWORD PTR [ebp+0x24]
  5b454f:	85 c0                	test   eax,eax
  5b4551:	74 07                	je     0x5b455a
  5b4553:	8b 52 04             	mov    edx,DWORD PTR [edx+0x4]
  5b4556:	03 d0                	add    edx,eax
  5b4558:	89 16                	mov    DWORD PTR [esi],edx
  5b455a:	8b 45 24             	mov    eax,DWORD PTR [ebp+0x24]
  5b455d:	85 c0                	test   eax,eax
  5b455f:	75 0d                	jne    0x5b456e
  5b4561:	85 c9                	test   ecx,ecx
  5b4563:	74 09                	je     0x5b456e
  5b4565:	8b 45 1c             	mov    eax,DWORD PTR [ebp+0x1c]
  5b4568:	8b 11                	mov    edx,DWORD PTR [ecx]
  5b456a:	03 d0                	add    edx,eax
  5b456c:	89 11                	mov    DWORD PTR [ecx],edx
  5b456e:	5f                   	pop    edi
  5b456f:	5e                   	pop    esi
  5b4570:	5d                   	pop    ebp
  5b4571:	b0 01                	mov    al,0x1
  5b4573:	5b                   	pop    ebx
  5b4574:	81 c4 18 01 00 00    	add    esp,0x118
  5b457a:	c2 0c 00             	ret    0xc
  5b457d:	5f                   	pop    edi
  5b457e:	5e                   	pop    esi
  5b457f:	5d                   	pop    ebp
  5b4580:	32 c0                	xor    al,al
  5b4582:	5b                   	pop    ebx
  5b4583:	81 c4 18 01 00 00    	add    esp,0x118
  5b4589:	c2 0c 00             	ret    0xc
  5b458c:	90                   	nop
  5b458d:	90                   	nop
  5b458e:	90                   	nop
  5b458f:	90                   	nop
