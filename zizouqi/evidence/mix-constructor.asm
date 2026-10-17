
gamemd_359.exe:     file format pei-i386


Disassembly of section .text:

005b3c20 <.text+0x1b2c20>:
  5b3c20:	81 ec dc 01 00 00    	sub    esp,0x1dc
  5b3c26:	53                   	push   ebx
  5b3c27:	56                   	push   esi
  5b3c28:	8b f1                	mov    esi,ecx
  5b3c2a:	33 db                	xor    ebx,ebx
  5b3c2c:	57                   	push   edi
  5b3c2d:	8d 4c 24 30          	lea    ecx,[esp+0x30]
  5b3c31:	89 5e 04             	mov    DWORD PTR [esi+0x4],ebx
  5b3c34:	89 5e 08             	mov    DWORD PTR [esi+0x8],ebx
  5b3c37:	89 5e 0c             	mov    DWORD PTR [esi+0xc],ebx
  5b3c3a:	88 5e 10             	mov    BYTE PTR [esi+0x10],bl
  5b3c3d:	88 5e 11             	mov    BYTE PTR [esi+0x11],bl
  5b3c40:	88 5e 12             	mov    BYTE PTR [esi+0x12],bl
  5b3c43:	89 5e 14             	mov    DWORD PTR [esi+0x14],ebx
  5b3c46:	89 5e 18             	mov    DWORD PTR [esi+0x18],ebx
  5b3c49:	89 5e 1c             	mov    DWORD PTR [esi+0x1c],ebx
  5b3c4c:	89 5e 20             	mov    DWORD PTR [esi+0x20],ebx
  5b3c4f:	89 5e 24             	mov    DWORD PTR [esi+0x24],ebx
  5b3c52:	c7 06 50 df 7e 00    	mov    DWORD PTR [esi],0x7edf50
  5b3c58:	a1 d0 c1 81 00       	mov    eax,ds:0x81c1d0
  5b3c5d:	c7 44 24 30 30 4c 7e 	mov    DWORD PTR [esp+0x30],0x7e4c30
  5b3c64:	00 
  5b3c65:	50                   	push   eax
  5b3c66:	ff 15 30 4c 7e 00    	call   DWORD PTR ds:0x7e4c30
  5b3c6c:	84 c0                	test   al,al
  5b3c6e:	75 0f                	jne    0x5b3c7f
  5b3c70:	e8 eb af 10 00       	call   0x6bec60
  5b3c75:	b9 01 00 00 00       	mov    ecx,0x1
  5b3c7a:	e8 d1 af 10 00       	call   0x6bec50
  5b3c7f:	8b 8c 24 ec 01 00 00 	mov    ecx,DWORD PTR [esp+0x1ec]
  5b3c86:	51                   	push   ecx
  5b3c87:	8d 4c 24 3c          	lea    ecx,[esp+0x3c]
  5b3c8b:	e8 60 fd eb ff       	call   0x4739f0
  5b3c90:	8b 54 24 50          	mov    edx,DWORD PTR [esp+0x50]
  5b3c94:	52                   	push   edx
  5b3c95:	e8 6e 17 22 00       	call   0x7d5408
  5b3c9a:	83 c4 04             	add    esp,0x4
  5b3c9d:	89 46 0c             	mov    DWORD PTR [esi+0xc],eax
  5b3ca0:	8d 44 24 38          	lea    eax,[esp+0x38]
  5b3ca4:	8d 8c 24 a4 00 00 00 	lea    ecx,[esp+0xa4]
  5b3cab:	68 b0 e7 a8 00       	push   0xa8e7b0
  5b3cb0:	6a 01                	push   0x1
  5b3cb2:	89 5c 24 20          	mov    DWORD PTR [esp+0x20],ebx
  5b3cb6:	89 5c 24 24          	mov    DWORD PTR [esp+0x24],ebx
  5b3cba:	89 44 24 28          	mov    DWORD PTR [esp+0x28],eax
  5b3cbe:	88 5c 24 2c          	mov    BYTE PTR [esp+0x2c],bl
  5b3cc2:	c7 44 24 1c 90 4d 7e 	mov    DWORD PTR [esp+0x1c],0x7e4d90
  5b3cc9:	00 
  5b3cca:	e8 81 f3 07 00       	call   0x633050
  5b3ccf:	53                   	push   ebx
  5b3cd0:	8d 4c 24 3c          	lea    ecx,[esp+0x3c]
  5b3cd4:	8d 7c 24 18          	lea    edi,[esp+0x18]
  5b3cd8:	e8 73 ff eb ff       	call   0x473c50
  5b3cdd:	84 c0                	test   al,al
  5b3cdf:	0f 84 b5 00 00 00    	je     0x5b3d9a
  5b3ce5:	8b 54 24 14          	mov    edx,DWORD PTR [esp+0x14]
  5b3ce9:	8d 4c 24 28          	lea    ecx,[esp+0x28]
  5b3ced:	6a 04                	push   0x4
  5b3cef:	51                   	push   ecx
  5b3cf0:	8d 4c 24 1c          	lea    ecx,[esp+0x1c]
  5b3cf4:	ff 52 08             	call   DWORD PTR [edx+0x8]
  5b3cf7:	66 39 5c 24 28       	cmp    WORD PTR [esp+0x28],bx
  5b3cfc:	75 51                	jne    0x5b3d4f
  5b3cfe:	8b 44 24 2a          	mov    eax,DWORD PTR [esp+0x2a]
  5b3d02:	8a c8                	mov    cl,al
  5b3d04:	d1 e8                	shr    eax,1
  5b3d06:	80 e1 01             	and    cl,0x1
  5b3d09:	24 01                	and    al,0x1
  5b3d0b:	88 4e 10             	mov    BYTE PTR [esi+0x10],cl
  5b3d0e:	88 46 11             	mov    BYTE PTR [esi+0x11],al
  5b3d11:	74 2c                	je     0x5b3d3f
  5b3d13:	8b 94 24 f0 01 00 00 	mov    edx,DWORD PTR [esp+0x1f0]
  5b3d1a:	8d 8c 24 a4 00 00 00 	lea    ecx,[esp+0xa4]
  5b3d21:	52                   	push   edx
  5b3d22:	e8 e9 f3 07 00       	call   0x633110
  5b3d27:	8d 44 24 14          	lea    eax,[esp+0x14]
  5b3d2b:	8d 8c 24 a4 00 00 00 	lea    ecx,[esp+0xa4]
  5b3d32:	50                   	push   eax
  5b3d33:	e8 88 f3 07 00       	call   0x6330c0
  5b3d38:	8d bc 24 a4 00 00 00 	lea    edi,[esp+0xa4]
  5b3d3f:	8b 17                	mov    edx,DWORD PTR [edi]
  5b3d41:	8d 44 24 0c          	lea    eax,[esp+0xc]
  5b3d45:	6a 06                	push   0x6
  5b3d47:	50                   	push   eax
  5b3d48:	8b cf                	mov    ecx,edi
  5b3d4a:	ff 52 08             	call   DWORD PTR [edx+0x8]
  5b3d4d:	eb 26                	jmp    0x5b3d75
  5b3d4f:	8d 4c 24 28          	lea    ecx,[esp+0x28]
  5b3d53:	6a 04                	push   0x4
  5b3d55:	8d 54 24 10          	lea    edx,[esp+0x10]
  5b3d59:	51                   	push   ecx
  5b3d5a:	52                   	push   edx
  5b3d5b:	e8 30 63 21 00       	call   0x7ca090
  5b3d60:	8b 54 24 20          	mov    edx,DWORD PTR [esp+0x20]
  5b3d64:	83 c4 0c             	add    esp,0xc
  5b3d67:	8d 44 24 10          	lea    eax,[esp+0x10]
  5b3d6b:	8d 4c 24 14          	lea    ecx,[esp+0x14]
  5b3d6f:	6a 02                	push   0x2
  5b3d71:	50                   	push   eax
  5b3d72:	ff 52 08             	call   DWORD PTR [edx+0x8]
  5b3d75:	0f bf 44 24 0c       	movsx  eax,WORD PTR [esp+0xc]
  5b3d7a:	8b 4c 24 0e          	mov    ecx,DWORD PTR [esp+0xe]
  5b3d7e:	89 46 14             	mov    DWORD PTR [esi+0x14],eax
  5b3d81:	8d 14 40             	lea    edx,[eax+eax*2]
  5b3d84:	89 4e 18             	mov    DWORD PTR [esi+0x18],ecx
  5b3d87:	c1 e2 02             	shl    edx,0x2
  5b3d8a:	52                   	push   edx
  5b3d8b:	e8 87 50 21 00       	call   0x7c8e17
  5b3d90:	83 c4 04             	add    esp,0x4
  5b3d93:	3b c3                	cmp    eax,ebx
  5b3d95:	89 46 20             	mov    DWORD PTR [esi+0x20],eax
  5b3d98:	75 1f                	jne    0x5b3db9
  5b3d9a:	8b 8c 24 c4 00 00 00 	mov    ecx,DWORD PTR [esp+0xc4]
  5b3da1:	c7 84 24 b8 00 00 00 	mov    DWORD PTR [esp+0xb8],0x7edf40
  5b3da8:	40 df 7e 00 
  5b3dac:	3b cb                	cmp    ecx,ebx
  5b3dae:	74 79                	je     0x5b3e29
  5b3db0:	6a 01                	push   0x1
  5b3db2:	e8 59 08 00 00       	call   0x5b4610
  5b3db7:	eb 70                	jmp    0x5b3e29
  5b3db9:	8b 4e 14             	mov    ecx,DWORD PTR [esi+0x14]
  5b3dbc:	8b 17                	mov    edx,DWORD PTR [edi]
  5b3dbe:	8d 0c 49             	lea    ecx,[ecx+ecx*2]
  5b3dc1:	c1 e1 02             	shl    ecx,0x2
  5b3dc4:	51                   	push   ecx
  5b3dc5:	50                   	push   eax
  5b3dc6:	8b cf                	mov    ecx,edi
  5b3dc8:	ff 52 08             	call   DWORD PTR [edx+0x8]
  5b3dcb:	6a 01                	push   0x1
  5b3dcd:	53                   	push   ebx
  5b3dce:	8d 4c 24 40          	lea    ecx,[esp+0x40]
  5b3dd2:	e8 c9 fd eb ff       	call   0x473ba0
  5b3dd7:	8b 54 24 44          	mov    edx,DWORD PTR [esp+0x44]
  5b3ddb:	8b ce                	mov    ecx,esi
  5b3ddd:	03 c2                	add    eax,edx
  5b3ddf:	89 46 1c             	mov    DWORD PTR [esi+0x1c],eax
  5b3de2:	8b 3d f0 ef ab 00    	mov    edi,DWORD PTR ds:0xabeff0
  5b3de8:	e8 a3 07 00 00       	call   0x5b4590
  5b3ded:	8b 57 04             	mov    edx,DWORD PTR [edi+0x4]
  5b3df0:	89 7e 08             	mov    DWORD PTR [esi+0x8],edi
  5b3df3:	89 56 04             	mov    DWORD PTR [esi+0x4],edx
  5b3df6:	8b 47 04             	mov    eax,DWORD PTR [edi+0x4]
  5b3df9:	3b c3                	cmp    eax,ebx
  5b3dfb:	74 03                	je     0x5b3e00
  5b3dfd:	89 70 08             	mov    DWORD PTR [eax+0x8],esi
  5b3e00:	89 77 04             	mov    DWORD PTR [edi+0x4],esi
  5b3e03:	8b 8c 24 c4 00 00 00 	mov    ecx,DWORD PTR [esp+0xc4]
  5b3e0a:	3b cb                	cmp    ecx,ebx
  5b3e0c:	c7 84 24 b8 00 00 00 	mov    DWORD PTR [esp+0xb8],0x7edf40
  5b3e13:	40 df 7e 00 
  5b3e17:	8b f9                	mov    edi,ecx
  5b3e19:	74 0e                	je     0x5b3e29
  5b3e1b:	e8 a0 41 e8 ff       	call   0x437fc0
  5b3e20:	57                   	push   edi
  5b3e21:	e8 17 4d 21 00       	call   0x7c8b3d
  5b3e26:	83 c4 04             	add    esp,0x4
  5b3e29:	8d 8c 24 b8 00 00 00 	lea    ecx,[esp+0xb8]
  5b3e30:	89 9c 24 c4 00 00 00 	mov    DWORD PTR [esp+0xc4],ebx
  5b3e37:	e8 14 5a 11 00       	call   0x6c9850
  5b3e3c:	8d 8c 24 a4 00 00 00 	lea    ecx,[esp+0xa4]
  5b3e43:	e8 08 5a 11 00       	call   0x6c9850
  5b3e48:	8d 4c 24 14          	lea    ecx,[esp+0x14]
  5b3e4c:	e8 3f 67 20 00       	call   0x7ba590
  5b3e51:	8d 8c 24 90 00 00 00 	lea    ecx,[esp+0x90]
  5b3e58:	c7 44 24 38 b0 16 7e 	mov    DWORD PTR [esp+0x38],0x7e16b0
  5b3e5f:	00 
  5b3e60:	89 9c 24 9c 00 00 00 	mov    DWORD PTR [esp+0x9c],ebx
  5b3e67:	e8 e4 6f e8 ff       	call   0x43ae50
  5b3e6c:	8d 4c 24 38          	lea    ecx,[esp+0x38]
  5b3e70:	c7 44 24 38 68 16 7e 	mov    DWORD PTR [esp+0x38],0x7e1668
  5b3e77:	00 
  5b3e78:	e8 03 dd e7 ff       	call   0x431b80
  5b3e7d:	8b c6                	mov    eax,esi
  5b3e7f:	5f                   	pop    edi
  5b3e80:	5e                   	pop    esi
  5b3e81:	5b                   	pop    ebx
  5b3e82:	81 c4 dc 01 00 00    	add    esp,0x1dc
  5b3e88:	c2 08 00             	ret    0x8
  5b3e8b:	90                   	nop
  5b3e8c:	90                   	nop
  5b3e8d:	90                   	nop
  5b3e8e:	90                   	nop
  5b3e8f:	90                   	nop
  5b3e90:	81 ec 04 03 00 00    	sub    esp,0x304
  5b3e96:	56                   	push   esi
  5b3e97:	8b 35 e0 ef ab 00    	mov    esi,DWORD PTR ds:0xabefe0
  5b3e9d:	57                   	push   edi
  5b3e9e:	8b f9                	mov    edi,ecx
  5b3ea0:	85 f6                	test   esi,esi
  5b3ea2:	0f 84 99 00 00 00    	je     0x5b3f41
  5b3ea8:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  5b3eab:	85 c0                	test   eax,eax
  5b3ead:	0f 84 8e 00 00 00    	je     0x5b3f41
  5b3eb3:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  5b3eb6:	85 c0                	test   eax,eax
  5b3eb8:	0f 84 83 00 00 00    	je     0x5b3f41
  5b3ebe:	8b 56 0c             	mov    edx,DWORD PTR [esi+0xc]
  5b3ec1:	8d 84 24 08 01 00 00 	lea    eax,[esp+0x108]
  5b3ec8:	8d 4c 24 08          	lea    ecx,[esp+0x8]
  5b3ecc:	50                   	push   eax
  5b3ecd:	51                   	push   ecx
  5b3ece:	6a 00                	push   0x0
  5b3ed0:	6a 00                	push   0x0
  5b3ed2:	52                   	push   edx
  5b3ed3:	e8 9b 77 21 00       	call   0x7cb673
  5b3ed8:	8d 84 24 1c 01 00 00 	lea    eax,[esp+0x11c]
  5b3edf:	8d 4c 24 1c          	lea    ecx,[esp+0x1c]
  5b3ee3:	50                   	push   eax
  5b3ee4:	51                   	push   ecx
  5b3ee5:	6a 00                	push   0x0
  5b3ee7:	8d 94 24 28 02 00 00 	lea    edx,[esp+0x228]
  5b3eee:	6a 00                	push   0x0
  5b3ef0:	52                   	push   edx
  5b3ef1:	e8 fa 60 21 00       	call   0x7c9ff0
  5b3ef6:	8d 84 24 30 02 00 00 	lea    eax,[esp+0x230]
  5b3efd:	57                   	push   edi
  5b3efe:	50                   	push   eax
  5b3eff:	e8 1c 4e 21 00       	call   0x7c8d20
  5b3f04:	83 c4 30             	add    esp,0x30
  5b3f07:	85 c0                	test   eax,eax
  5b3f09:	74 05                	je     0x5b3f10
  5b3f0b:	8b 76 04             	mov    esi,DWORD PTR [esi+0x4]
  5b3f0e:	eb 90                	jmp    0x5b3ea0
  5b3f10:	85 f6                	test   esi,esi
  5b3f12:	74 2d                	je     0x5b3f41
  5b3f14:	8b 46 24             	mov    eax,DWORD PTR [esi+0x24]
  5b3f17:	85 c0                	test   eax,eax
  5b3f19:	74 10                	je     0x5b3f2b
  5b3f1b:	8a 4e 12             	mov    cl,BYTE PTR [esi+0x12]
  5b3f1e:	84 c9                	test   cl,cl
  5b3f20:	74 09                	je     0x5b3f2b
  5b3f22:	50                   	push   eax
  5b3f23:	e8 15 4c 21 00       	call   0x7c8b3d
  5b3f28:	83 c4 04             	add    esp,0x4
  5b3f2b:	c7 46 24 00 00 00 00 	mov    DWORD PTR [esi+0x24],0x0
  5b3f32:	c6 46 12 00          	mov    BYTE PTR [esi+0x12],0x0
  5b3f36:	5f                   	pop    edi
  5b3f37:	b0 01                	mov    al,0x1
  5b3f39:	5e                   	pop    esi
  5b3f3a:	81 c4 04 03 00 00    	add    esp,0x304
  5b3f40:	c3                   	ret
  5b3f41:	5f                   	pop    edi
  5b3f42:	32 c0                	xor    al,al
  5b3f44:	5e                   	pop    esi
  5b3f45:	81 c4 04 03 00 00    	add    esp,0x304
  5b3f4b:	c3                   	ret
  5b3f4c:	90                   	nop
  5b3f4d:	90                   	nop
  5b3f4e:	90                   	nop
  5b3f4f:	90                   	nop
  5b3f50:	53                   	push   ebx
  5b3f51:	56                   	push   esi
  5b3f52:	8b f1                	mov    esi,ecx
  5b3f54:	33 db                	xor    ebx,ebx
  5b3f56:	8b 46 0c             	mov    eax,DWORD PTR [esi+0xc]
  5b3f59:	c7 06 50 df 7e 00    	mov    DWORD PTR [esi],0x7edf50
  5b3f5f:	3b c3                	cmp    eax,ebx
  5b3f61:	74 09                	je     0x5b3f6c
  5b3f63:	50                   	push   eax
  5b3f64:	e8 7f 54 21 00       	call   0x7c93e8
  5b3f69:	83 c4 04             	add    esp,0x4
  5b3f6c:	8b 46 24             	mov    eax,DWORD PTR [esi+0x24]
  5b3f6f:	3b c3                	cmp    eax,ebx
  5b3f71:	74 11                	je     0x5b3f84
  5b3f73:	38 5e 12             	cmp    BYTE PTR [esi+0x12],bl
  5b3f76:	74 0c                	je     0x5b3f84
  5b3f78:	50                   	push   eax
  5b3f79:	e8 bf 4b 21 00       	call   0x7c8b3d
  5b3f7e:	83 c4 04             	add    esp,0x4
  5b3f81:	88 5e 12             	mov    BYTE PTR [esi+0x12],bl
  5b3f84:	8b 46 20             	mov    eax,DWORD PTR [esi+0x20]
  5b3f87:	89 5e 24             	mov    DWORD PTR [esi+0x24],ebx
  5b3f8a:	3b c3                	cmp    eax,ebx
  5b3f8c:	74 0c                	je     0x5b3f9a
  5b3f8e:	50                   	push   eax
  5b3f8f:	e8 a9 4b 21 00       	call   0x7c8b3d
  5b3f94:	83 c4 04             	add    esp,0x4
  5b3f97:	89 5e 20             	mov    DWORD PTR [esi+0x20],ebx
  5b3f9a:	3b f3                	cmp    esi,ebx
  5b3f9c:	74 20                	je     0x5b3fbe
  5b3f9e:	8b 4e 04             	mov    ecx,DWORD PTR [esi+0x4]
  5b3fa1:	3b cb                	cmp    ecx,ebx
  5b3fa3:	74 19                	je     0x5b3fbe
  5b3fa5:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  5b3fa8:	3b c3                	cmp    eax,ebx
  5b3faa:	74 12                	je     0x5b3fbe
  5b3fac:	89 48 04             	mov    DWORD PTR [eax+0x4],ecx
  5b3faf:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  5b3fb2:	8b 4e 08             	mov    ecx,DWORD PTR [esi+0x8]
  5b3fb5:	89 48 08             	mov    DWORD PTR [eax+0x8],ecx
  5b3fb8:	89 5e 08             	mov    DWORD PTR [esi+0x8],ebx
  5b3fbb:	89 5e 04             	mov    DWORD PTR [esi+0x4],ebx
  5b3fbe:	3b f3                	cmp    esi,ebx
  5b3fc0:	c7 06 0c 1b 7e 00    	mov    DWORD PTR [esi],0x7e1b0c
  5b3fc6:	74 20                	je     0x5b3fe8
  5b3fc8:	8b 4e 04             	mov    ecx,DWORD PTR [esi+0x4]
  5b3fcb:	3b cb                	cmp    ecx,ebx
  5b3fcd:	74 19                	je     0x5b3fe8
  5b3fcf:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  5b3fd2:	3b c3                	cmp    eax,ebx
  5b3fd4:	74 12                	je     0x5b3fe8
  5b3fd6:	89 48 04             	mov    DWORD PTR [eax+0x4],ecx
  5b3fd9:	8b 56 04             	mov    edx,DWORD PTR [esi+0x4]
  5b3fdc:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  5b3fdf:	89 42 08             	mov    DWORD PTR [edx+0x8],eax
  5b3fe2:	89 5e 08             	mov    DWORD PTR [esi+0x8],ebx
  5b3fe5:	89 5e 04             	mov    DWORD PTR [esi+0x4],ebx
  5b3fe8:	5e                   	pop    esi
  5b3fe9:	5b                   	pop    ebx
  5b3fea:	c3                   	ret
  5b3feb:	90                   	nop
  5b3fec:	90                   	nop
  5b3fed:	90                   	nop
  5b3fee:	90                   	nop
  5b3fef:	90                   	nop
  5b3ff0:	8b 02                	mov    eax,DWORD PTR [edx]
  5b3ff2:	85 c0                	test   eax,eax
  5b3ff4:	74 17                	je     0x5b400d
  5b3ff6:	56                   	push   esi
  5b3ff7:	8b 71 08             	mov    esi,DWORD PTR [ecx+0x8]
  5b3ffa:	8b 50 08             	mov    edx,DWORD PTR [eax+0x8]
  5b3ffd:	3b d6                	cmp    edx,esi
  5b3fff:	8d 50 04             	lea    edx,[eax+0x4]
  5b4002:	7c 02                	jl     0x5b4006
  5b4004:	8b d0                	mov    edx,eax
  5b4006:	8b 02                	mov    eax,DWORD PTR [edx]
  5b4008:	85 c0                	test   eax,eax
  5b400a:	75 ee                	jne    0x5b3ffa
  5b400c:	5e                   	pop    esi
  5b400d:	89 0a                	mov    DWORD PTR [edx],ecx
  5b400f:	c7 01 00 00 00 00    	mov    DWORD PTR [ecx],0x0
  5b4015:	c7 41 04 00 00 00 00 	mov    DWORD PTR [ecx+0x4],0x0
  5b401c:	c3                   	ret
  5b401d:	90                   	nop
  5b401e:	90                   	nop
  5b401f:	90                   	nop
  5b4020:	8b c2                	mov    eax,edx
  5b4022:	56                   	push   esi
  5b4023:	85 c0                	test   eax,eax
  5b4025:	74 1d                	je     0x5b4044
  5b4027:	8b 50 08             	mov    edx,DWORD PTR [eax+0x8]
  5b402a:	3b d1                	cmp    edx,ecx
  5b402c:	75 09                	jne    0x5b4037
  5b402e:	8b 70 0c             	mov    esi,DWORD PTR [eax+0xc]
  5b4031:	85 f6                	test   esi,esi
  5b4033:	75 11                	jne    0x5b4046
  5b4035:	3b d1                	cmp    edx,ecx
  5b4037:	7d 05                	jge    0x5b403e
  5b4039:	8b 40 04             	mov    eax,DWORD PTR [eax+0x4]
  5b403c:	eb 02                	jmp    0x5b4040
  5b403e:	8b 00                	mov    eax,DWORD PTR [eax]
  5b4040:	85 c0                	test   eax,eax
  5b4042:	75 e3                	jne    0x5b4027
  5b4044:	33 c0                	xor    eax,eax
  5b4046:	5e                   	pop    esi
  5b4047:	c3                   	ret
  5b4048:	90                   	nop
  5b4049:	90                   	nop
  5b404a:	90                   	nop
  5b404b:	90                   	nop
  5b404c:	90                   	nop
  5b404d:	90                   	nop
  5b404e:	90                   	nop
  5b404f:	90                   	nop
  5b4050:	8b c2                	mov    eax,edx
  5b4052:	56                   	push   esi
  5b4053:	85 c0                	test   eax,eax
  5b4055:	74 26                	je     0x5b407d
  5b4057:	8b 50 08             	mov    edx,DWORD PTR [eax+0x8]
  5b405a:	3b d1                	cmp    edx,ecx
  5b405c:	75 09                	jne    0x5b4067
  5b405e:	8b 70 0c             	mov    esi,DWORD PTR [eax+0xc]
  5b4061:	85 f6                	test   esi,esi
  5b4063:	75 11                	jne    0x5b4076
  5b4065:	3b d1                	cmp    edx,ecx
  5b4067:	7d 05                	jge    0x5b406e
  5b4069:	8b 40 04             	mov    eax,DWORD PTR [eax+0x4]
  5b406c:	eb 02                	jmp    0x5b4070
  5b406e:	8b 00                	mov    eax,DWORD PTR [eax]
  5b4070:	85 c0                	test   eax,eax
  5b4072:	75 e3                	jne    0x5b4057
  5b4074:	5e                   	pop    esi
  5b4075:	c3                   	ret
  5b4076:	c7 40 0c 00 00 00 00 	mov    DWORD PTR [eax+0xc],0x0
  5b407d:	5e                   	pop    esi
  5b407e:	c3                   	ret
  5b407f:	90                   	nop
  5b4080:	56                   	push   esi
  5b4081:	8b f1                	mov    esi,ecx
  5b4083:	85 f6                	test   esi,esi
  5b4085:	74 20                	je     0x5b40a7
  5b4087:	8b 0e                	mov    ecx,DWORD PTR [esi]
  5b4089:	85 c9                	test   ecx,ecx
  5b408b:	74 05                	je     0x5b4092
  5b408d:	e8 ee ff ff ff       	call   0x5b4080
  5b4092:	8b 4e 04             	mov    ecx,DWORD PTR [esi+0x4]
  5b4095:	85 c9                	test   ecx,ecx
  5b4097:	74 05                	je     0x5b409e
  5b4099:	e8 e2 ff ff ff       	call   0x5b4080
  5b409e:	56                   	push   esi
  5b409f:	e8 99 4a 21 00       	call   0x7c8b3d
  5b40a4:	83 c4 04             	add    esp,0x4
  5b40a7:	5e                   	pop    esi
  5b40a8:	c3                   	ret
  5b40a9:	90                   	nop
  5b40aa:	90                   	nop
  5b40ab:	90                   	nop
  5b40ac:	90                   	nop
  5b40ad:	90                   	nop
  5b40ae:	90                   	nop
  5b40af:	90                   	nop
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
  5b40df:	8b                   	.byte 0x8b
