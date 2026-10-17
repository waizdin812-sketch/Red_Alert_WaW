
gamemd_359.exe:     file format pei-i386


Disassembly of section .text:

007dcfc4 <.text+0x3dbfc4>:
  7dcfc4:	55                   	push   ebp
  7dcfc5:	8b ec                	mov    ebp,esp
  7dcfc7:	51                   	push   ecx
  7dcfc8:	51                   	push   ecx
  7dcfc9:	56                   	push   esi
  7dcfca:	33 f6                	xor    esi,esi
  7dcfcc:	39 35 a0 82 b7 00    	cmp    DWORD PTR ds:0xb782a0,esi
  7dcfd2:	57                   	push   edi
  7dcfd3:	89 75 f8             	mov    DWORD PTR [ebp-0x8],esi
  7dcfd6:	75 2a                	jne    0x7dd002
  7dcfd8:	8b 45 08             	mov    eax,DWORD PTR [ebp+0x8]
  7dcfdb:	8b d0                	mov    edx,eax
  7dcfdd:	80 38 00             	cmp    BYTE PTR [eax],0x0
  7dcfe0:	0f 84 0e 01 00 00    	je     0x7dd0f4
  7dcfe6:	8a 0a                	mov    cl,BYTE PTR [edx]
  7dcfe8:	80 f9 61             	cmp    cl,0x61
  7dcfeb:	7c 0a                	jl     0x7dcff7
  7dcfed:	80 f9 7a             	cmp    cl,0x7a
  7dcff0:	7f 05                	jg     0x7dcff7
  7dcff2:	80 e9 20             	sub    cl,0x20
  7dcff5:	88 0a                	mov    BYTE PTR [edx],cl
  7dcff7:	42                   	inc    edx
  7dcff8:	80 3a 00             	cmp    BYTE PTR [edx],0x0
  7dcffb:	75 e9                	jne    0x7dcfe6
  7dcffd:	e9 f2 00 00 00       	jmp    0x7dd0f4
  7dd002:	bf a4 8b b7 00       	mov    edi,0xb78ba4
  7dd007:	57                   	push   edi
  7dd008:	ff 15 c8 11 7e 00    	call   DWORD PTR ds:0x7e11c8
  7dd00e:	39 35 a0 8b b7 00    	cmp    DWORD PTR ds:0xb78ba0,esi
  7dd014:	74 18                	je     0x7dd02e
  7dd016:	57                   	push   edi
  7dd017:	ff 15 cc 11 7e 00    	call   DWORD PTR ds:0x7e11cc
  7dd01d:	6a 13                	push   0x13
  7dd01f:	e8 d1 09 ff ff       	call   0x7cd9f5
  7dd024:	59                   	pop    ecx
  7dd025:	c7 45 fc 01 00 00 00 	mov    DWORD PTR [ebp-0x4],0x1
  7dd02c:	eb 03                	jmp    0x7dd031
  7dd02e:	89 75 fc             	mov    DWORD PTR [ebp-0x4],esi
  7dd031:	a1 a0 82 b7 00       	mov    eax,ds:0xb782a0
  7dd036:	3b c6                	cmp    eax,esi
  7dd038:	75 3d                	jne    0x7dd077
  7dd03a:	39 75 fc             	cmp    DWORD PTR [ebp-0x4],esi
  7dd03d:	74 0a                	je     0x7dd049
  7dd03f:	6a 13                	push   0x13
  7dd041:	e8 10 0a ff ff       	call   0x7cda56
  7dd046:	59                   	pop    ecx
  7dd047:	eb 07                	jmp    0x7dd050
  7dd049:	57                   	push   edi
  7dd04a:	ff 15 cc 11 7e 00    	call   DWORD PTR ds:0x7e11cc
  7dd050:	8b 45 08             	mov    eax,DWORD PTR [ebp+0x8]
  7dd053:	8b d0                	mov    edx,eax
  7dd055:	80 38 00             	cmp    BYTE PTR [eax],0x0
  7dd058:	0f 84 96 00 00 00    	je     0x7dd0f4
  7dd05e:	8a 0a                	mov    cl,BYTE PTR [edx]
  7dd060:	80 f9 61             	cmp    cl,0x61
  7dd063:	7c 0a                	jl     0x7dd06f
  7dd065:	80 f9 7a             	cmp    cl,0x7a
  7dd068:	7f 05                	jg     0x7dd06f
  7dd06a:	80 e9 20             	sub    cl,0x20
  7dd06d:	88 0a                	mov    BYTE PTR [edx],cl
  7dd06f:	42                   	inc    edx
  7dd070:	80 3a 00             	cmp    BYTE PTR [edx],0x0
  7dd073:	75 e9                	jne    0x7dd05e
  7dd075:	eb 7d                	jmp    0x7dd0f4
  7dd077:	53                   	push   ebx
  7dd078:	6a 01                	push   0x1
  7dd07a:	56                   	push   esi
  7dd07b:	56                   	push   esi
  7dd07c:	56                   	push   esi
  7dd07d:	6a ff                	push   0xffffffff
  7dd07f:	ff 75 08             	push   DWORD PTR [ebp+0x8]
  7dd082:	be 00 02 00 00       	mov    esi,0x200
  7dd087:	56                   	push   esi
  7dd088:	50                   	push   eax
  7dd089:	e8 34 40 ff ff       	call   0x7d10c2
  7dd08e:	8b d8                	mov    ebx,eax
  7dd090:	83 c4 20             	add    esp,0x20
  7dd093:	85 db                	test   ebx,ebx
  7dd095:	74 39                	je     0x7dd0d0
  7dd097:	53                   	push   ebx
  7dd098:	e8 93 c3 fe ff       	call   0x7c9430
  7dd09d:	85 c0                	test   eax,eax
  7dd09f:	59                   	pop    ecx
  7dd0a0:	89 45 f8             	mov    DWORD PTR [ebp-0x8],eax
  7dd0a3:	74 2b                	je     0x7dd0d0
  7dd0a5:	6a 01                	push   0x1
  7dd0a7:	6a 00                	push   0x0
  7dd0a9:	53                   	push   ebx
  7dd0aa:	50                   	push   eax
  7dd0ab:	6a ff                	push   0xffffffff
  7dd0ad:	ff 75 08             	push   DWORD PTR [ebp+0x8]
  7dd0b0:	56                   	push   esi
  7dd0b1:	ff 35 a0 82 b7 00    	push   DWORD PTR ds:0xb782a0
  7dd0b7:	e8 06 40 ff ff       	call   0x7d10c2
  7dd0bc:	83 c4 20             	add    esp,0x20
  7dd0bf:	85 c0                	test   eax,eax
  7dd0c1:	74 0d                	je     0x7dd0d0
  7dd0c3:	ff 75 f8             	push   DWORD PTR [ebp-0x8]
  7dd0c6:	ff 75 08             	push   DWORD PTR [ebp+0x8]
  7dd0c9:	e8 22 7b ff ff       	call   0x7d4bf0
  7dd0ce:	59                   	pop    ecx
  7dd0cf:	59                   	pop    ecx
  7dd0d0:	83 7d fc 00          	cmp    DWORD PTR [ebp-0x4],0x0
  7dd0d4:	5b                   	pop    ebx
  7dd0d5:	74 0a                	je     0x7dd0e1
  7dd0d7:	6a 13                	push   0x13
  7dd0d9:	e8 78 09 ff ff       	call   0x7cda56
  7dd0de:	59                   	pop    ecx
  7dd0df:	eb 07                	jmp    0x7dd0e8
  7dd0e1:	57                   	push   edi
  7dd0e2:	ff 15 cc 11 7e 00    	call   DWORD PTR ds:0x7e11cc
  7dd0e8:	ff 75 f8             	push   DWORD PTR [ebp-0x8]
  7dd0eb:	e8 f8 c2 fe ff       	call   0x7c93e8
  7dd0f0:	8b 45 08             	mov    eax,DWORD PTR [ebp+0x8]
  7dd0f3:	59                   	pop    ecx
  7dd0f4:	5f                   	pop    edi
  7dd0f5:	5e                   	pop    esi
  7dd0f6:	c9                   	leave
  7dd0f7:	c3                   	ret
  7dd0f8:	55                   	push   ebp
  7dd0f9:	8b ec                	mov    ebp,esp
  7dd0fb:	51                   	push   ecx
