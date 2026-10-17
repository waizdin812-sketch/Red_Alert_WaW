
gamemd_359.exe:     file format pei-i386


Disassembly of section .text:

004a1de0 <.text+0xa0de0>:
  4a1de0:	53                   	push   ebx
  4a1de1:	55                   	push   ebp
  4a1de2:	8b 6c 24 0c          	mov    ebp,DWORD PTR [esp+0xc]
  4a1de6:	33 db                	xor    ebx,ebx
  4a1de8:	56                   	push   esi
  4a1de9:	3b eb                	cmp    ebp,ebx
  4a1deb:	57                   	push   edi
  4a1dec:	8b f1                	mov    esi,ecx
  4a1dee:	0f 84 4c 01 00 00    	je     0x4a1f40
  4a1df4:	8b 7c 24 18          	mov    edi,DWORD PTR [esp+0x18]
  4a1df8:	3b fb                	cmp    edi,ebx
  4a1dfa:	0f 8e 40 01 00 00    	jle    0x4a1f40
  4a1e00:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  4a1e03:	3b c3                	cmp    eax,ebx
  4a1e05:	74 54                	je     0x4a1e5b
  4a1e07:	ba 04 00 00 00       	mov    edx,0x4
  4a1e0c:	3b c2                	cmp    eax,edx
  4a1e0e:	73 4b                	jae    0x4a1e5b
  4a1e10:	8a 4d 00             	mov    cl,BYTE PTR [ebp+0x0]
  4a1e13:	88 4c 30 08          	mov    BYTE PTR [eax+esi*1+0x8],cl
  4a1e17:	8b 4e 04             	mov    ecx,DWORD PTR [esi+0x4]
  4a1e1a:	41                   	inc    ecx
  4a1e1b:	8b c1                	mov    eax,ecx
  4a1e1d:	89 4e 04             	mov    DWORD PTR [esi+0x4],ecx
  4a1e20:	3b c2                	cmp    eax,edx
  4a1e22:	75 31                	jne    0x4a1e55
  4a1e24:	8a c1                	mov    al,cl
  4a1e26:	88 46 0c             	mov    BYTE PTR [esi+0xc],al
  4a1e29:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  4a1e2c:	40                   	inc    eax
  4a1e2d:	3b c2                	cmp    eax,edx
  4a1e2f:	73 0c                	jae    0x4a1e3d
  4a1e31:	8a 4e 08             	mov    cl,BYTE PTR [esi+0x8]
  4a1e34:	88 4c 06 08          	mov    BYTE PTR [esi+eax*1+0x8],cl
  4a1e38:	40                   	inc    eax
  4a1e39:	3b c2                	cmp    eax,edx
  4a1e3b:	72 f4                	jb     0x4a1e31
  4a1e3d:	8b 0e                	mov    ecx,DWORD PTR [esi]
  4a1e3f:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  4a1e42:	51                   	push   ecx
  4a1e43:	8d 4c 24 18          	lea    ecx,[esp+0x18]
  4a1e47:	89 44 24 18          	mov    DWORD PTR [esp+0x18],eax
  4a1e4b:	e8 60 01 00 00       	call   0x4a1fb0
  4a1e50:	89 06                	mov    DWORD PTR [esi],eax
  4a1e52:	89 5e 04             	mov    DWORD PTR [esi+0x4],ebx
  4a1e55:	45                   	inc    ebp
  4a1e56:	4f                   	dec    edi
  4a1e57:	3b fb                	cmp    edi,ebx
  4a1e59:	7f a5                	jg     0x4a1e00
  4a1e5b:	8b c7                	mov    eax,edi
  4a1e5d:	c1 e8 02             	shr    eax,0x2
  4a1e60:	8b d0                	mov    edx,eax
  4a1e62:	48                   	dec    eax
  4a1e63:	85 d2                	test   edx,edx
  4a1e65:	74 4f                	je     0x4a1eb6
  4a1e67:	40                   	inc    eax
  4a1e68:	89 44 24 14          	mov    DWORD PTR [esp+0x14],eax
  4a1e6c:	f7 d8                	neg    eax
  4a1e6e:	8d 04 87             	lea    eax,[edi+eax*4]
  4a1e71:	89 44 24 18          	mov    DWORD PTR [esp+0x18],eax
  4a1e75:	8b 06                	mov    eax,DWORD PTR [esi]
  4a1e77:	8b cd                	mov    ecx,ebp
  4a1e79:	f7 d0                	not    eax
  4a1e7b:	bf 04 00 00 00       	mov    edi,0x4
  4a1e80:	8b d0                	mov    edx,eax
  4a1e82:	33 db                	xor    ebx,ebx
  4a1e84:	8a 19                	mov    bl,BYTE PTR [ecx]
  4a1e86:	81 e2 ff 00 00 00    	and    edx,0xff
  4a1e8c:	33 d3                	xor    edx,ebx
  4a1e8e:	c1 e8 08             	shr    eax,0x8
  4a1e91:	8b 14 95 b4 f7 81 00 	mov    edx,DWORD PTR [edx*4+0x81f7b4]
  4a1e98:	33 c2                	xor    eax,edx
  4a1e9a:	41                   	inc    ecx
  4a1e9b:	4f                   	dec    edi
  4a1e9c:	75 e2                	jne    0x4a1e80
  4a1e9e:	f7 d0                	not    eax
  4a1ea0:	89 06                	mov    DWORD PTR [esi],eax
  4a1ea2:	8b 44 24 14          	mov    eax,DWORD PTR [esp+0x14]
  4a1ea6:	83 c5 04             	add    ebp,0x4
  4a1ea9:	48                   	dec    eax
  4a1eaa:	89 44 24 14          	mov    DWORD PTR [esp+0x14],eax
  4a1eae:	75 c5                	jne    0x4a1e75
  4a1eb0:	8b 7c 24 18          	mov    edi,DWORD PTR [esp+0x18]
  4a1eb4:	33 db                	xor    ebx,ebx
  4a1eb6:	3b fb                	cmp    edi,ebx
  4a1eb8:	0f 8e 82 00 00 00    	jle    0x4a1f40
  4a1ebe:	89 7c 24 14          	mov    DWORD PTR [esp+0x14],edi
  4a1ec2:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  4a1ec5:	8a 4d 00             	mov    cl,BYTE PTR [ebp+0x0]
  4a1ec8:	3b c3                	cmp    eax,ebx
  4a1eca:	75 03                	jne    0x4a1ecf
  4a1ecc:	89 5e 08             	mov    DWORD PTR [esi+0x8],ebx
  4a1ecf:	88 4c 30 08          	mov    BYTE PTR [eax+esi*1+0x8],cl
  4a1ed3:	8b 4e 04             	mov    ecx,DWORD PTR [esi+0x4]
  4a1ed6:	41                   	inc    ecx
  4a1ed7:	bf 04 00 00 00       	mov    edi,0x4
  4a1edc:	8b c1                	mov    eax,ecx
  4a1ede:	89 4e 04             	mov    DWORD PTR [esi+0x4],ecx
  4a1ee1:	3b c7                	cmp    eax,edi
  4a1ee3:	75 4f                	jne    0x4a1f34
  4a1ee5:	8a c1                	mov    al,cl
  4a1ee7:	88 46 0c             	mov    BYTE PTR [esi+0xc],al
  4a1eea:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  4a1eed:	40                   	inc    eax
  4a1eee:	3b c7                	cmp    eax,edi
  4a1ef0:	73 0c                	jae    0x4a1efe
  4a1ef2:	8a 4e 08             	mov    cl,BYTE PTR [esi+0x8]
  4a1ef5:	88 4c 06 08          	mov    BYTE PTR [esi+eax*1+0x8],cl
  4a1ef9:	40                   	inc    eax
  4a1efa:	3b c7                	cmp    eax,edi
  4a1efc:	72 f4                	jb     0x4a1ef2
  4a1efe:	8b 56 08             	mov    edx,DWORD PTR [esi+0x8]
  4a1f01:	8b 06                	mov    eax,DWORD PTR [esi]
  4a1f03:	89 54 24 18          	mov    DWORD PTR [esp+0x18],edx
  4a1f07:	8d 4c 24 18          	lea    ecx,[esp+0x18]
  4a1f0b:	f7 d0                	not    eax
  4a1f0d:	8b d0                	mov    edx,eax
  4a1f0f:	33 db                	xor    ebx,ebx
  4a1f11:	8a 19                	mov    bl,BYTE PTR [ecx]
  4a1f13:	81 e2 ff 00 00 00    	and    edx,0xff
  4a1f19:	33 d3                	xor    edx,ebx
  4a1f1b:	c1 e8 08             	shr    eax,0x8
  4a1f1e:	8b 14 95 b4 f7 81 00 	mov    edx,DWORD PTR [edx*4+0x81f7b4]
  4a1f25:	33 c2                	xor    eax,edx
  4a1f27:	41                   	inc    ecx
  4a1f28:	4f                   	dec    edi
  4a1f29:	75 e2                	jne    0x4a1f0d
  4a1f2b:	f7 d0                	not    eax
  4a1f2d:	33 db                	xor    ebx,ebx
  4a1f2f:	89 06                	mov    DWORD PTR [esi],eax
  4a1f31:	89 5e 04             	mov    DWORD PTR [esi+0x4],ebx
  4a1f34:	8b 44 24 14          	mov    eax,DWORD PTR [esp+0x14]
  4a1f38:	45                   	inc    ebp
  4a1f39:	48                   	dec    eax
  4a1f3a:	89 44 24 14          	mov    DWORD PTR [esp+0x14],eax
  4a1f3e:	75 82                	jne    0x4a1ec2
  4a1f40:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  4a1f43:	3b c3                	cmp    eax,ebx
  4a1f45:	74 59                	je     0x4a1fa0
  4a1f47:	8a c8                	mov    cl,al
  4a1f49:	88 4c 30 08          	mov    BYTE PTR [eax+esi*1+0x8],cl
  4a1f4d:	8b 46 04             	mov    eax,DWORD PTR [esi+0x4]
  4a1f50:	40                   	inc    eax
  4a1f51:	83 f8 04             	cmp    eax,0x4
  4a1f54:	73 0d                	jae    0x4a1f63
  4a1f56:	8a 56 08             	mov    dl,BYTE PTR [esi+0x8]
  4a1f59:	88 54 06 08          	mov    BYTE PTR [esi+eax*1+0x8],dl
  4a1f5d:	40                   	inc    eax
  4a1f5e:	83 f8 04             	cmp    eax,0x4
  4a1f61:	72 f3                	jb     0x4a1f56
  4a1f63:	8b 46 08             	mov    eax,DWORD PTR [esi+0x8]
  4a1f66:	8b 36                	mov    esi,DWORD PTR [esi]
  4a1f68:	89 44 24 14          	mov    DWORD PTR [esp+0x14],eax
  4a1f6c:	8d 44 24 14          	lea    eax,[esp+0x14]
  4a1f70:	f7 d6                	not    esi
  4a1f72:	b9 04 00 00 00       	mov    ecx,0x4
  4a1f77:	8b d6                	mov    edx,esi
  4a1f79:	33 db                	xor    ebx,ebx
  4a1f7b:	8a 18                	mov    bl,BYTE PTR [eax]
  4a1f7d:	81 e2 ff 00 00 00    	and    edx,0xff
  4a1f83:	33 d3                	xor    edx,ebx
  4a1f85:	c1 ee 08             	shr    esi,0x8
  4a1f88:	8b 14 95 b4 f7 81 00 	mov    edx,DWORD PTR [edx*4+0x81f7b4]
  4a1f8f:	33 f2                	xor    esi,edx
  4a1f91:	40                   	inc    eax
  4a1f92:	49                   	dec    ecx
  4a1f93:	75 e2                	jne    0x4a1f77
  4a1f95:	f7 d6                	not    esi
  4a1f97:	8b c6                	mov    eax,esi
  4a1f99:	5f                   	pop    edi
  4a1f9a:	5e                   	pop    esi
  4a1f9b:	5d                   	pop    ebp
  4a1f9c:	5b                   	pop    ebx
  4a1f9d:	c2 08 00             	ret    0x8
  4a1fa0:	8b 06                	mov    eax,DWORD PTR [esi]
  4a1fa2:	5f                   	pop    edi
  4a1fa3:	5e                   	pop    esi
  4a1fa4:	5d                   	pop    ebp
  4a1fa5:	5b                   	pop    ebx
  4a1fa6:	c2 08 00             	ret    0x8
  4a1fa9:	90                   	nop
  4a1faa:	90                   	nop
  4a1fab:	90                   	nop
  4a1fac:	90                   	nop
  4a1fad:	90                   	nop
  4a1fae:	90                   	nop
  4a1faf:	90                   	nop
  4a1fb0:	8b 44 24 04          	mov    eax,DWORD PTR [esp+0x4]
  4a1fb4:	56                   	push   esi
  4a1fb5:	8b f2                	mov    esi,edx
  4a1fb7:	4a                   	dec    edx
  4a1fb8:	85 f6                	test   esi,esi
  4a1fba:	f7 d0                	not    eax
  4a1fbc:	74 23                	je     0x4a1fe1
  4a1fbe:	53                   	push   ebx
  4a1fbf:	8d 72 01             	lea    esi,[edx+0x1]
  4a1fc2:	8b d0                	mov    edx,eax
  4a1fc4:	33 db                	xor    ebx,ebx
  4a1fc6:	8a 19                	mov    bl,BYTE PTR [ecx]
  4a1fc8:	81 e2 ff 00 00 00    	and    edx,0xff
  4a1fce:	33 d3                	xor    edx,ebx
  4a1fd0:	c1 e8 08             	shr    eax,0x8
  4a1fd3:	8b 14 95 b4 f7 81 00 	mov    edx,DWORD PTR [edx*4+0x81f7b4]
  4a1fda:	33 c2                	xor    eax,edx
  4a1fdc:	41                   	inc    ecx
  4a1fdd:	4e                   	dec    esi
  4a1fde:	75 e2                	jne    0x4a1fc2
  4a1fe0:	5b                   	pop    ebx
  4a1fe1:	f7 d0                	not    eax
  4a1fe3:	5e                   	pop    esi
  4a1fe4:	c2 04 00             	ret    0x4
  4a1fe7:	90                   	nop
  4a1fe8:	90                   	nop
  4a1fe9:	90                   	nop
  4a1fea:	90                   	nop
  4a1feb:	90                   	nop
  4a1fec:	90                   	nop
  4a1fed:	90                   	nop
  4a1fee:	90                   	nop
  4a1fef:	90                   	nop
  4a1ff0:	8b c2                	mov    eax,edx
  4a1ff2:	8a 11                	mov    dl,BYTE PTR [ecx]
  4a1ff4:	84 d2                	test   dl,dl
  4a1ff6:	f7 d0                	not    eax
  4a1ff8:	74 26                	je     0x4a2020
  4a1ffa:	56                   	push   esi
  4a1ffb:	8b f0                	mov    esi,eax
  4a1ffd:	81 e2 ff 00 00 00    	and    edx,0xff
  4a2003:	81 e6 ff 00 00 00    	and    esi,0xff
  4a2009:	33 d6                	xor    edx,esi
  4a200b:	c1 e8 08             	shr    eax,0x8
  4a200e:	8b 14 95 b4 f7 81 00 	mov    edx,DWORD PTR [edx*4+0x81f7b4]
  4a2015:	33 c2                	xor    eax,edx
  4a2017:	8a 51 01             	mov    dl,BYTE PTR [ecx+0x1]
  4a201a:	41                   	inc    ecx
  4a201b:	84 d2                	test   dl,dl
  4a201d:	75 dc                	jne    0x4a1ffb
  4a201f:	5e                   	pop    esi
  4a2020:	f7 d0                	not    eax
  4a2022:	c3                   	ret
  4a2023:	90                   	nop
  4a2024:	90                   	nop
  4a2025:	90                   	nop
  4a2026:	90                   	nop
  4a2027:	90                   	nop
  4a2028:	90                   	nop
  4a2029:	90                   	nop
  4a202a:	90                   	nop
  4a202b:	90                   	nop
  4a202c:	90                   	nop
  4a202d:	90                   	nop
  4a202e:	90                   	nop
  4a202f:	90                   	nop
