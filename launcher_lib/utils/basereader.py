import struct
import io
import os
import time
from pathlib import Path
import zlib
import numpy as np
import cv2
from PIL import Image
import ctypes
import psutil
# import win32api

# from pymem import Pymem


# ============================================================
# Blowfish 解密器 (严格按照 Westwood MIX 格式文档实现)
# ============================================================

_BF_P_INIT = [
    0x243F6A88, 0x85A308D3, 0x13198A2E, 0x03707344,
    0xA4093822, 0x299F31D0, 0x082EFA98, 0xEC4E6C89,
    0x452821E6, 0x38D01377, 0xBE5466CF, 0x34E90C6C,
    0xC0AC29B7, 0xC97C50DD, 0x3F84D5B5, 0xB5470917,
    0x9216D5D9, 0x8979FB1B
]

def _bf_sboxes():
    s0=[0xD1310BA6,0x98DFB5AC,0x2FFD72DB,0xD01ADFB7,0xB8E1AFED,0x6A267E96,0xBA7C9045,0xF12C7F99,0x24A19947,0xB3916CF7,0x0801F2E2,0x858EFC16,0x636920D8,0x71574E69,0xA458FEA3,0xF4933D7E,0x0D95748F,0x728EB658,0x718BCD58,0x82154AEE,0x7B54A41D,0xC25A59B5,0x9C30D539,0x2AF26013,0xC5D1B023,0x286085F0,0xCA417918,0xB8DB38EF,0x8E79DCB0,0x603A180E,0x6C9E0E8B,0xB01E8A3E,0xD71577C1,0xBD314B27,0x78AF2FDA,0x55605C60,0xE65525F3,0xAA55AB94,0x57489862,0x63E81440,0x55CA396A,0x2AAB10B6,0xB4CC5C34,0x1141E8CE,0xA15486AF,0x7C72E993,0xB3EE1411,0x636FBC2A,0x2BA9C55D,0x741831F6,0xCE5C3E16,0x9B87931E,0xAFD6BA33,0x6C24CF5C,0x7A325381,0x28958677,0x3B8F4898,0x6B4BB9AF,0xC4BFE81B,0x66282193,0x61D809CC,0xFB21A991,0x487CAC60,0x5DEC8032,0xEF845D5D,0xE98575B1,0xDC262302,0xEB651B88,0x23893E81,0xD396ACC5,0x0F6D6FF3,0x83F44239,0x2E0B4482,0xA4842004,0x69C8F04A,0x9E1F9B5E,0x21C66842,0xF6E96C9A,0x670C9C61,0xABD388F0,0x6A51A0D2,0xD8542F68,0x960FA728,0xAB5133A3,0x6EEF0B6C,0x137A3BE4,0xBA3BF050,0x7EFB2A98,0xA1F1651D,0x39AF0176,0x66CA593E,0x82430E88,0x8CEE8619,0x456F9FB4,0x7D84A5C3,0x3B8B5EBE,0xE06F75D8,0x85C12073,0x401A449F,0x56C16AA6,0x4ED3AA62,0x363F7706,0x1BFEDF72,0x429B023D,0x37D0D724,0xD00A1248,0xDB0FEAD3,0x49F1C09B,0x075372C9,0x80991B7B,0x25D479D8,0xF6E8DEF7,0xE3FE501A,0xB6794C3B,0x976CE0BD,0x04C006BA,0xC1A94FB6,0x409F60C4,0x5E5C9EC2,0x196A2463,0x68FB6FAF,0x3E6C53B5,0x1339B2EB,0x3B52EC6F,0x6DFC511F,0x9B30952C,0xCC814544,0xAF5EBD09,0xBEE3D004,0xDE334AFD,0x660F2807,0x192E4BB3,0xC0CBA857,0x45C8740F,0xD20B5F39,0xB9D3FBDB,0x5579C0BD,0x1A60320A,0xD6A100C6,0x402C7279,0x679F25FE,0xFB1FA3CC,0x8EA5E9F8,0xDB3222F8,0x3C7516DF,0xFD616B15,0x2F501EC8,0xAD0552AB,0x323DB5FA,0xFD238760,0x53317B48,0x3E00DF82,0x9E5C57BB,0xCA6F8CA0,0x1A87562E,0xDF1769DB,0xD542A8F6,0x287EFFC3,0xAC6732C6,0x8C4F5573,0x695B27B0,0xBBCA58C8,0xE1FFA35D,0xB8F011A0,0x10FA3D98,0xFD2183B8,0x4AFCB56C,0x2DD1D35B,0x9A53E479,0xB6F84565,0xD28E49BC,0x4BFB9790,0xE1DDF2DA,0xA4CB7E33,0x62FB1341,0xCEE4C6E8,0xEF20CADA,0x36774C01,0xD07E9EFE,0x2BF11FB4,0x95DBDA4D,0xAE909198,0xEAAD8E71,0x6B93D5A0,0xD08ED1D0,0xAFC725E0,0x8E3C5B2F,0x8E7594B7,0x8FF6E2FB,0xF2122B64,0x8888B812,0x900DF01C,0x4FAD5EA0,0x688FC31C,0xD1CFF191,0xB3A8C1AD,0x2F2F2218,0xBE0E1777,0xEA752DFE,0x8B021FA1,0xE5A0CC0F,0xB56F74E8,0x18ACF3D6,0xCE89E299,0xB4A84FE0,0xFD13E0B7,0x7CC43B81,0xD2ADA8D9,0x165FA266,0x80957705,0x93CC7314,0x211A1477,0xE6AD2065,0x77B5FA86,0xC75442F5,0xFB9D35CF,0xEBCDAF0C,0x7B3E89A0,0xD6411BD3,0xAE1E7E49,0x00250E2D,0x2071B35E,0x226800BB,0x57B8E0AF,0x2464369B,0xF009B91E,0x5563911D,0x59DFA6AA,0x78C14389,0xD95A537F,0x207D5BA2,0x02E5B9C5,0x83260376,0x6295CFA9,0x11C81968,0x4E734A41,0xB3472DCA,0x7B14A94A,0x1B510052,0x9A532915,0xD60F573F,0xBC9BC6E4,0x2B60A476,0x81E67400,0x08BA6FB5,0x571BE91F,0xF296EC6B,0x2A0DD915,0xB6636521,0xE7B9F9B6,0xFF34052E,0xC5855664,0x53B02D5D,0xA99F8FA1,0x08BA4799,0x6E85076A]
    s1=[0x4B7A70E9,0xB5B32944,0xDB75092E,0xC4192623,0xAD6EA6B0,0x49A7DF7D,0x9CEE60B8,0x8FEDB266,0xECAA8C71,0x699A17FF,0x5664526C,0xC2B19EE1,0x193602A5,0x75094C29,0xA0591340,0xE4183A3E,0x3F54989A,0x5B429D65,0x6B8FE4D6,0x99F73FD6,0xA1D29C07,0xEFE830F5,0x4D2D38E6,0xF0255DC1,0x4CDD2086,0x8470EB26,0x6382E9C6,0x021ECC5E,0x09686B3F,0x3EBAEFC9,0x3C971814,0x6B6A70A1,0x687F3584,0x52A0E286,0xB79C5305,0xAA500737,0x3E07841C,0x7FDEAE5C,0x8E7D44EC,0x5716F2B8,0xB03ADA37,0xF0500C0D,0xF01C1F04,0x0200B3FF,0xAE0CF51A,0x3CB574B2,0x25837A58,0xDC0921BD,0xD19113F9,0x7CA92FF6,0x94324773,0x22F54701,0x3AE5E581,0x37C2DADC,0xC8B57634,0x9AF3DDA7,0xA9446146,0x0FD0030E,0xECC8C73E,0xA4751E41,0xE238CD99,0x3BEA0E2F,0x3280BBA1,0x183EB331,0x4E548B38,0x4F6DB908,0x6F420D03,0xF60A04BF,0x2CB81290,0x24977C79,0x5679B072,0xBCAF89AF,0xDE9A771F,0xD9930810,0xB38BAE12,0xDCCF3F2E,0x5512721F,0x2E6B7124,0x501ADDE6,0x9F84CD87,0x7A584718,0x7408DA17,0xBC9F9ABC,0xE94B7D8C,0xEC7AEC3A,0xDB851DFA,0x63094366,0xC464C3D2,0xEF1C1847,0x3215D908,0xDD433B37,0x24C2BA16,0x12A14D43,0x2A65C451,0x50940002,0x133AE4DD,0x71DFF89E,0x10314E55,0x81AC77D6,0x5F11199B,0x043556F1,0xD7A3C76B,0x3C11183B,0x5924A509,0xF28FE6ED,0x97F1FBFA,0x9EBABF2C,0x1E153C6E,0x86E34570,0xEAE96FB1,0x860E5E0A,0x5A3E2AB3,0x771FE71C,0x4E3D06FA,0x2965DCB9,0x99E71D0F,0x803E89D6,0x5266C825,0x2E4CC978,0x9C10B36A,0xC6150EBA,0x94E2EA78,0xA5FC3C53,0x1E0A2DF4,0xF2F74EA7,0x361D2B3D,0x1939260F,0x19C27960,0x5223A708,0xF71312B6,0xEBADFE6E,0xEAC31F66,0xE3BC4595,0xA67BC883,0xB17F37D1,0x018CFF28,0xC332DDEF,0xBE6C5AA5,0x65582185,0x68AB9802,0xEECEA50F,0xDB2F953B,0x2AEF7DAD,0x5B6E2F84,0x1521B628,0x29076170,0xECDD4775,0x619F1510,0x13CCA830,0xEB61BD96,0x0334FE1E,0xAA0363CF,0xB5735C90,0x4C70A239,0xD59E9E0B,0xCBAADE14,0xEECC86BC,0x60622CA7,0x9CAB5CAB,0xB2F3846E,0x648B1EAF,0x19BDF0CA,0xA02369B9,0x655ABB50,0x40685A32,0x3C2AB4B3,0x319EE9D5,0xC021B8F7,0x9B540B19,0x875FA099,0x95F7997E,0x623D7DA8,0xF837889A,0x97E32D77,0x11ED935F,0x16681281,0x0E358829,0xC7E61FD6,0x96DEDFA1,0x7858BA99,0x57F584A5,0x1B227263,0x9B83C3FF,0x1AC24696,0xCDB30AEB,0x532E3054,0x8FD948E4,0x6DBC3128,0x58EBF2EF,0x34C6FFEA,0xFE28ED61,0xEE7C3C73,0x5D4A14D9,0xE864B7E3,0x42105D14,0x203E13E0,0x45EEE2B6,0xA3AAABEA,0xDB6C4F15,0xFACB4FD0,0xC742F442,0xEF6ABBB5,0x654F3B1D,0x41CD2105,0xD81E799E,0x86854DC7,0xE44B476A,0x3D816250,0xCF62A1F2,0x5B8D2646,0xFC8883A0,0xC1C7B6A3,0x7F1524C3,0x69CB7492,0x47848A0B,0x5692B285,0x095BBF00,0xAD19489D,0x1462B174,0x23820E00,0x58428D2A,0x0C55F5EA,0x1DADF43E,0x233F7061,0x3372F092,0x8D937E41,0xD65FECF1,0x6C223BDB,0x7CDE3759,0xCBEE7460,0x4085F2A7,0xCE77326E,0xA6078084,0x19F8509E,0xE8EFD855,0x61D99735,0xA969A7AA,0xC50C06C2,0x5A04ABFC,0x800BCADC,0x9E447A2E,0xC3453484,0xFDD56705,0x0E1E9EC9,0xDB73DBD3,0x105588CD,0x675FDA79,0xE3674340,0xC5C43465,0x713E38D8,0x3D28F89E,0xF16DFF20,0x153E21E7,0x8FB03D4A,0xE6E39F2B,0xDB83ADF7]
    s2=[0xE93D5A68,0x948140F7,0xF64C261C,0x94692934,0x411520F7,0x7602D4F7,0xBCF46B2E,0xD4A20068,0xD4082471,0x3320F46A,0x43B7D4B7,0x500061AF,0x1E39F62E,0x97244546,0x14214F74,0xBF8B8840,0x4D95FC1D,0x96B591AF,0x70F4DDD3,0x66A02F45,0xBFBC09EC,0x03BD9785,0x7FAC6DD0,0x31CB8504,0x96EB27B3,0x55FD3941,0xDA2547E6,0xABCA0A9A,0x28507825,0x530429F4,0x0A2C86DA,0xE9B66DFB,0x68DC1462,0xD7486900,0x680EC0A4,0x27A18DEE,0x4F3FFEA2,0xE887AD8C,0xB58CE006,0x7AF4D6B6,0xAACE1E7C,0xD3375FEC,0xCE78A399,0x406B2A42,0x20FE9E35,0xD9F385B9,0xEE39D7AB,0x3B124E8B,0x1DC9FAF7,0x4B6D1856,0x26A36631,0xEAE397B2,0x3A6EFA74,0xDD5B4332,0x6841E7F7,0xCA7820FB,0xFB0AF54E,0xD8FEB397,0x454056AC,0xBA489527,0x55533A3A,0x20838D87,0xFE6BA9B7,0xD096954B,0x55A867BC,0xA1159A58,0xCCA92963,0x99E1DB33,0xA62A4A56,0x3F3125F9,0x5EF47E1C,0x9029317C,0xFDF8E802,0x04272F70,0x80BB155C,0x05282CE3,0x95C11548,0xE4C66D22,0x48C1133F,0xC70F86DC,0x07F9C9EE,0x41041F0F,0x404779A4,0x5D886E17,0x325F51EB,0xD59BC0D1,0xF2BCC18F,0x41113564,0x257B7834,0x602A9C60,0xDFF8E8A3,0x1F636C1B,0x0E12B4C2,0x02E1329E,0xAF664FD1,0xCAD18115,0x6B2395E0,0x333E92E1,0x3B240B62,0xEEBEB922,0x85B2A20E,0xE6BA0D99,0xDE720C8C,0x2DA2F728,0xD0127845,0x95B794FD,0x647D0862,0xE7CCF5F0,0x5449A36F,0x877D48FA,0xC39DFD27,0xF33E8D1E,0x0A476341,0x992EFF74,0x3A6F6EAB,0xF4F8FD37,0xA812DC60,0xA1EBDDF8,0x991BE14C,0xDB6E6B0D,0xC67B5510,0x6D672C37,0x2765D43B,0xDCD0E804,0xF1290DC7,0xCC00FFA3,0xB5390F92,0x690FED0B,0x667B9FFB,0xCEDB7D9C,0xA091CF0B,0xD9155EA3,0xBB132F88,0x515BAD24,0x7B9479BF,0x763BD6EB,0x37392EB3,0xCC115979,0x8026E297,0xF42E312D,0x6842ADA7,0xC66A2B3B,0x12754CCC,0x782EF11C,0x6A124237,0xB79251E7,0x06A1BBE6,0x4BFB6350,0x1A6B1018,0x11CAEDFA,0x3D25BDD8,0xE2E1C3C9,0x44421659,0x0A121386,0xD90CEC6E,0xD5ABEA2A,0x64AF674E,0xDA86A85F,0xBEBFE988,0x64E4C3FE,0x9DBC8057,0xF0F7C086,0x60787BF8,0x6003604D,0xD1FD8346,0xF6381FB0,0x7745AE04,0xD736FCCC,0x83426B33,0xF01EAB71,0xB0804187,0x3C005E5F,0x77A057BE,0xBDE8AE24,0x55464299,0xBF582E61,0x4E58F48F,0xF2DDFDA2,0xF474EF38,0x8789BDC2,0x5366F9C3,0xC8B38E74,0xB475F255,0x46FCD9B9,0x7AEB2661,0x8B1DDF84,0x846A0E79,0x915F95E2,0x466E598E,0x20B45770,0x8CD55591,0xC902DE4C,0xB90BACE1,0xBB8205D0,0x11A86248,0x7574A99E,0xB77F19B6,0xE0A9DC09,0x662D09A1,0xC4324633,0xE85A1F02,0x09F0BE8C,0x4A99A025,0x1D6EFE10,0x1AB93D1D,0x0BA5A4DF,0xA186F20F,0x2868F169,0xDCB7DA83,0x573906FE,0xA1E2CE9B,0x4FCD7F52,0x50115E01,0xA70683FA,0xA002B5C4,0x0DE6D027,0x9AF88C27,0x773F8641,0xC3604C06,0x61A806B5,0xF0177A28,0xC0F586E0,0x006058AA,0x30DC7D62,0x11E69ED7,0x2338EA63,0x53C2DD94,0xC2C21634,0xBBCBEE56,0x90BCB6DE,0xEBFC7DA1,0xCE591D76,0x6F05E409,0x4B7C0188,0x39720A3D,0x7C927C24,0x86E3725F,0x724D9DB9,0x1AC15BB4,0xD39EB8FC,0xED545578,0x08FCA5B5,0xD83D7CD3,0x4DAD0FC4,0x1E50EF5E,0xB161E6F8,0xA28514D9,0x6C51133C,0x6FD5C7E7,0x56E14EC4,0x362ABFCE,0xDDC6C837,0xD79A3234,0x92638212,0x670EFA8E,0x406000E0]
    s3=[0x3A39CE37,0xD3FAF5CF,0xABC27737,0x5AC52D1B,0x5CB0679E,0x4FA33742,0xD3822740,0x99BC9BBE,0xD5118E9D,0xBF0F7315,0xD62D1C7E,0xC700C47B,0xB78C1B6B,0x21A19045,0xB26EB1BE,0x6A366EB4,0x5748AB2F,0xBC946E79,0xC6A376D2,0x6549C2C8,0x530FF8EE,0x468DDE7D,0xD5730A1D,0x4CD04DC6,0x2939BBDB,0xA9BA4650,0xAC9526E8,0xBE5EE304,0xA1FAD5F0,0x6A2D519A,0x63EF8CE2,0x9A86EE22,0xC089C2B8,0x43242EF6,0xA51E03AA,0x9CF2D0A4,0x83C061BA,0x9BE96A4D,0x8FE51550,0xBA645BD6,0x2826A2F9,0xA73A3AE1,0x4BA99586,0xEF5562E9,0xC72FEFD3,0xF752F7DA,0x3F046F69,0x77FA0A59,0x80E4A915,0x87B08601,0x9B09E6AD,0x3B3EE593,0xE990FD5A,0x9E34D797,0x2CF0B7D9,0x022B8B51,0x96D5AC3A,0x017DA67D,0xD1CF3ED6,0x7C7D2D28,0x1F9F25CF,0xADF2B89B,0x5AD6B472,0x5A88F54C,0xE029AC71,0xE019A5E6,0x47B0ACFD,0xED93FA9B,0xE8D3C48D,0x283B57CC,0xF8D56629,0x79132E28,0x785F0191,0xED756055,0xF7960E44,0xE3D35E8C,0x15056DD4,0x88F46DBA,0x03A16125,0x0564F0BD,0xC3EB9E15,0x3C9057A2,0x97271AEC,0xA93A072A,0x1B3F6D9B,0x1E6321F5,0xF59C66FB,0x26DCF319,0x7533D928,0xB155FDF5,0x03563482,0x8ABA3CBB,0x28517711,0xC20AD9F8,0xABCC5167,0xCCAD925F,0x4DE81751,0x3830DC8E,0x379D5862,0x9320F991,0xEA7A90C2,0xFB3E7BCE,0x5121CE64,0x774FBE32,0xA8B6E37E,0xC3293D46,0x48DE5369,0x6413E680,0xA2AE0810,0xDD6DB224,0x69852DFD,0x09072166,0xB39A460A,0x6445C0DD,0x586CDECF,0x1C20C8AE,0x5BBEF7DD,0x1B588D40,0xCCD2017F,0x6BB4E3BB,0xDDA26A7E,0x3A59FF45,0x3E350A44,0xBCB4CDD5,0x72EACEA8,0xFA6484BB,0x8D6612AE,0xBF3C6F47,0xD29BE463,0x542F5D9E,0xAEC2771B,0xF64E6370,0x740E0D8D,0xE75B1357,0xF8721671,0xAF537D5D,0x4040CB08,0x4EB4E2CC,0x34D2466A,0x0115AF84,0xE1B00428,0x95983A1D,0x06B89FB4,0xCE6EA048,0x6F3F3B82,0x3520AB82,0x011A1D4B,0x277227F8,0x611560B1,0xE7933FDC,0xBB3A792B,0x344525BD,0xA08839E1,0x51CE794B,0x2F32C9B7,0xA01FBAC9,0xE01CC87E,0xBCC7D1F6,0xCF0111C3,0xA1E8AAC7,0x1A908749,0xD44FBD9A,0xD0DADECB,0xD50ADA38,0x0339C32A,0xC6913667,0x8DF9317C,0xE0B12B4F,0xF79E59B7,0x43F5BB3A,0xF2D519FF,0x27D9459C,0xBF97222C,0x15E6FC2A,0x0F91FC71,0x9B941525,0xFAE59361,0xCEB69CEB,0xC2A86459,0x12BAA8D1,0xB6C1075E,0xE3056A0C,0x10D25065,0xCB03A442,0xE0EC6E0E,0x1698DB3B,0x4C98A0BE,0x3278E964,0x9F1F9532,0xE0D392DF,0xD3A0342B,0x8971F21E,0x1B0A7441,0x4BA3348C,0xC5BE7120,0xC37632D8,0xDF359F8D,0x9B992F2E,0xE60B6F47,0x0FE3F11D,0xE54CDA54,0x1EDAD891,0xCE6279CF,0xCD3E7E6F,0x1618B166,0xFD2C1D05,0x848FD2C5,0xF6FB2299,0xF523F357,0xA6327623,0x93A83531,0x56CCCD02,0xACF08162,0x5A75EBB5,0x6E163697,0x88D273CC,0xDE966292,0x81B949D0,0x4C50901B,0x71C65614,0xE6C6C7BD,0x327A140A,0x45E1D006,0xC3F27B9A,0xC9AA53FD,0x62A80F00,0xBB25BFE2,0x35BDD2F6,0x71126905,0xB2040222,0xB6CBCF7C,0xCD769C2B,0x53113EC0,0x1640E3D3,0x38ABBD60,0x2547ADF0,0xBA38209C,0xF746CE76,0x77AFA1C5,0x20756060,0x85CBFE4E,0x8AE88DD8,0x7AAAF9B0,0x4CF9AA7E,0x1948C25C,0x02FB8A8C,0x01C36AE4,0xD6EBE1F9,0x90D4F869,0xA65CDEA0,0x3F09252D,0xC208E69F,0xB74E6132,0xCE77E25B,0x578FDFE3,0x3AC372E6]
    return [s0,s1,s2,s3]

class _BlowfishWW:
    """Westwood Blowfish 解密器，严格按照 mix_format.txt 中的 C++ 代码实现"""
    def __init__(self, key: bytes):
        self.p = list(_BF_P_INIT)
        sboxes = _bf_sboxes()
        self.s = [list(s) for s in sboxes]
        j = 0
        cb_key = len(key)
        for i in range(18):
            a = key[j]; j = (j+1) % cb_key
            b = key[j]; j = (j+1) % cb_key
            c = key[j]; j = (j+1) % cb_key
            d = key[j]; j = (j+1) % cb_key
            self.p[i] ^= (a<<24)|(b<<16)|(c<<8)|d
        dl, dr = 0, 0
        for i in range(0, 18, 2):
            dl, dr = self._enc(dl, dr)
            self.p[i] = dl; self.p[i+1] = dr
        for i in range(4):
            for j in range(0, 256, 2):
                dl, dr = self._enc(dl, dr)
                self.s[i][j] = dl; self.s[i][j+1] = dr

    def _S(self, x, i):
        return self.s[i][(x >> ((3-i)<<3)) & 0xFF]

    def _f(self, x):
        return (((self._S(x,0) + self._S(x,1)) & 0xFFFFFFFF) ^ self._S(x,2)) + self._S(x,3) & 0xFFFFFFFF

    def _enc(self, xl, xr):
        Xl, Xr = xl, xr
        Xl ^= self.p[0]; Xl &= 0xFFFFFFFF
        for i in range(1, 17, 2):
            Xr ^= self._f(Xl) ^ self.p[i]; Xr &= 0xFFFFFFFF
            Xl ^= self._f(Xr) ^ self.p[i+1]; Xl &= 0xFFFFFFFF
        Xr ^= self.p[17]; Xr &= 0xFFFFFFFF
        return Xr, Xl

    def _dec(self, xl, xr):
        Xl, Xr = xl, xr
        Xl ^= self.p[17]; Xl &= 0xFFFFFFFF
        for i in range(16, 0, -2):
            Xr ^= self._f(Xl) ^ self.p[i]; Xr &= 0xFFFFFFFF
            Xl ^= self._f(Xr) ^ self.p[i-1]; Xl &= 0xFFFFFFFF
        Xr ^= self.p[0]; Xr &= 0xFFFFFFFF
        return Xr, Xl

    @staticmethod
    def _rev(v):
        return struct.unpack(">I", struct.pack("<I", v))[0]

    def decipher(self, data: bytes) -> bytes:
        """解密数据块 (大端序字节翻转)"""
        result = bytearray()
        for i in range(0, (len(data)//8)*8, 8):
            a = struct.unpack_from("<I", data, i)[0]
            b = struct.unpack_from("<I", data, i+4)[0]
            a, b = self._rev(a), self._rev(b)
            a, b = self._dec(a, b)
            a, b = self._rev(a), self._rev(b)
            result += struct.pack("<II", a, b)
        return bytes(result)


def _get_blowfish_key(key_source: bytes) -> bytes:
    """
    从 80 字节的 key_source 计算 56 字节的 Blowfish 密钥
    严格按照 mix_format.txt 中的 get_blowfish_key / process_predata / init_pubkey 实现
    """
    # Westwood 公钥字符串 (自定义 Base64 编码)
    pubkey_str = "AihRvNoIbTn85FZRYNZRcT+i6KpU+maCsEqr3Q5q+LDB5tH7Tz2qQ38V"
    char2num = {}
    for idx, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"):
        char2num[c] = idx

    # 解码公钥字符串
    keytmp = bytearray()
    i = 0
    while i < len(pubkey_str):
        tmp = char2num.get(pubkey_str[i], 0); i += 1
        tmp = (tmp << 6) | char2num.get(pubkey_str[i], 0); i += 1
        tmp = (tmp << 6) | char2num.get(pubkey_str[i], 0); i += 1
        tmp = (tmp << 6) | char2num.get(pubkey_str[i], 0); i += 1
        keytmp.append((tmp >> 16) & 0xFF)
        keytmp.append((tmp >> 8) & 0xFF)
        keytmp.append(tmp & 0xFF)

    # 按 ASN.1 DER 格式解析: 02 [length] [data...]
    if keytmp[0] != 0x02:
        raise ValueError("公钥格式错误")
    pos = 1
    if keytmp[pos] & 0x80:
        num_len_bytes = keytmp[pos] & 0x7F
        keylen = 0
        for j in range(num_len_bytes):
            keylen = (keylen << 8) | keytmp[pos + 1 + j]
        pos += 1 + num_len_bytes
    else:
        keylen = keytmp[pos]
        pos += 1
    key_data = keytmp[pos:pos + keylen]

    # 大端序转为 Python 大整数
    pubkey_n = int.from_bytes(key_data, byteorder='big')
    pubkey_e = 0x10001  # 65537
    pubkey_bitlen = pubkey_n.bit_length()
    pubkey_len = pubkey_bitlen - 1

    # a = (pubkey.len - 1) / 8
    a = (pubkey_len - 1) // 8
    # pre_len = (55 / a + 1) * (a + 1)
    pre_len = (55 // a + 1) * (a + 1)

    # process_predata: 每次取 a+1 字节，RSA 运算后输出 a 字节
    buf = bytearray()
    pos = 0
    remaining = pre_len
    while a + 1 <= remaining:
        block = key_source[pos:pos + a + 1]
        n2 = int.from_bytes(block, byteorder='little')
        n3 = pow(n2, pubkey_e, pubkey_n)
        result = n3.to_bytes(max((n3.bit_length() + 7) // 8, a), byteorder='little')
        buf.extend(result[:a])
        remaining -= (a + 1)
        pos += (a + 1)

    return bytes(buf[:56])


class MixReader:

    INDEX_ENTRY_SIZE = 12

    # ==========================
    # TS CRC TABLE (Westwood)
    # ==========================
    TS_CRC_TABLE = [
        0x00000000,0x77073096,0xEE0E612C,0x990951BA,
        0x076DC419,0x706AF48F,0xE963A535,0x9E6495A3,
        0x0EDB8832,0x79DCB8A4,0xE0D5E91E,0x97D2D988,
        0x09B64C2B,0x7EB17CBD,0xE7B82D07,0x90BF1D91,
        0x1DB71064,0x6AB020F2,0xF3B97148,0x84BE41DE,
        0x1ADAD47D,0x6DDDE4EB,0xF4D4B551,0x83D385C7,
        0x136C9856,0x646BA8C0,0xFD62F97A,0x8A65C9EC,
        0x14015C4F,0x63066CD9,0xFA0F3D63,0x8D080DF5,
        0x3B6E20C8,0x4C69105E,0xD56041E4,0xA2677172,
        0x3C03E4D1,0x4B04D447,0xD20D85FD,0xA50AB56B,
        0x35B5A8FA,0x42B2986C,0xDBBBC9D6,0xACBCF940,
        0x32D86CE3,0x45DF5C75,0xDCD60DCF,0xABD13D59,
        0x26D930AC,0x51DE003A,0xC8D75180,0xBFD06116,
        0x21B4F4B5,0x56B3C423,0xCFBA9599,0xB8BDA50F,
        0x2802B89E,0x5F058808,0xC60CD9B2,0xB10BE924,
        0x2F6F7C87,0x58684C11,0xC1611DAB,0xB6662D3D,
        0x76DC4190,0x01DB7106,0x98D220BC,0xEFD5102A,
        0x71B18589,0x06B6B51F,0x9FBFE4A5,0xE8B8D433,
        0x7807C9A2,0x0F00F934,0x9609A88E,0xE10E9818,
        0x7F6A0DBB,0x086D3D2D,0x91646C97,0xE6635C01,
        0x6B6B51F4,0x1C6C6162,0x856530D8,0xF262004E,
        0x6C0695ED,0x1B01A57B,0x8208F4C1,0xF50FC457,
        0x65B0D9C6,0x12B7E950,0x8BBEB8EA,0xFCB9887C,
        0x62DD1DDF,0x15DA2D49,0x8CD37CF3,0xFBD44C65,
        0x4DB26158,0x3AB551CE,0xA3BC0074,0xD4BB30E2,
        0x4ADFA541,0x3DD895D7,0xA4D1C46D,0xD3D6F4FB,
        0x4369E96A,0x346ED9FC,0xAD678846,0xDA60B8D0,
        0x44042D73,0x33031DE5,0xAA0A4C5F,0xDD0D7CC9,
        0x5005713C,0x270241AA,0xBE0B1010,0xC90C2086,
        0x5768B525,0x206F85B3,0xB966D409,0xCE61E49F,
        0x5EDEF90E,0x29D9C998,0xB0D09822,0xC7D7A8B4,
        0x59B33D17,0x2EB40D81,0xB7BD5C3B,0xC0BA6CAD,
        0xEDB88320,0x9ABFB3B6,0x03B6E20C,0x74B1D29A,
        0xEAD54739,0x9DD277AF,0x04DB2615,0x73DC1683,
        0xE3630B12,0x94643B84,0x0D6D6A3E,0x7A6A5AA8,
        0xE40ECF0B,0x9309FF9D,0x0A00AE27,0x7D079EB1,
        0xF00F9344,0x8708A3D2,0x1E01F268,0x6906C2FE,
        0xF762575D,0x806567CB,0x196C3671,0x6E6B06E7,
        0xFED41B76,0x89D32BE0,0x10DA7A5A,0x67DD4ACC,
        0xF9B9DF6F,0x8EBEEFF9,0x17B7BE43,0x60B08ED5,
        0xD6D6A3E8,0xA1D1937E,0x38D8C2C4,0x4FDFF252,
        0xD1BB67F1,0xA6BC5767,0x3FB506DD,0x48B2364B,
        0xD80D2BDA,0xAF0A1B4C,0x36034AF6,0x41047A60,
        0xDF60EFC3,0xA867DF55,0x316E8EEF,0x4669BE79,
        0xCB61B38C,0xBC66831A,0x256FD2A0,0x5268E236,
        0xCC0C7795,0xBB0B4703,0x220216B9,0x5505262F,
        0xC5BA3BBE,0xB2BD0B28,0x2BB45A92,0x5CB36A04,
        0xC2D7FFA7,0xB5D0CF31,0x2CD99E8B,0x5BDEAE1D,
        0x9B64C2B0,0xEC63F226,0x756AA39C,0x026D930A,
        0x9C0906A9,0xEB0E363F,0x72076785,0x05005713,
        0x95BF4A82,0xE2B87A14,0x7BB12BAE,0x0CB61B38,
        0x92D28E9B,0xE5D5BE0D,0x7CDCEFB7,0x0BDBDF21,
        0x86D3D2D4,0xF1D4E242,0x68DDB3F8,0x1FDA836E,
        0x81BE16CD,0xF6B9265B,0x6FB077E1,0x18B74777,
        0x88085AE6,0xFF0F6A70,0x66063BCA,0x11010B5C,
        0x8F659EFF,0xF862AE69,0x616BFFD3,0x166CCF45,
        0xA00AE278,0xD70DD2EE,0x4E048354,0x3903B3C2,
        0xA7672661,0xD06016F7,0x4969474D,0x3E6E77DB,
        0xAED16A4A,0xD9D65ADC,0x40DF0B66,0x37D83BF0,
        0xA9BCAE53,0xDEBB9EC5,0x47B2CF7F,0x30B5FFE9,
        0xBDBDF21C,0xCABAC28A,0x53B39330,0x24B4A3A6,
        0xBAD03605,0xCDD70693,0x54DE5729,0x23D967BF,
        0xB3667A2E,0xC4614AB8,0x5D681B02,0x2A6F2B94,
        0xB40BBE37,0xC30C8EA1,0x5A05DF1B,0x2D02EF8D
    ]

    class Entry:
        def __init__(self, hash, offset, size):
            self.hash = hash
            self.offset = offset
            self.size = size

    # ==========================
    # 工具函数
    # ==========================

    @staticmethod
    def read_u16(b, o=0):
        return struct.unpack_from("<H", b, o)[0]

    @staticmethod
    def read_u32(b, o=0):
        return struct.unpack_from("<I", b, o)[0]

    @staticmethod
    def mix_hash_ts(name: str):
        crc = 0
        for ch in name:
            c = ord(ch)
            if 65 <= c <= 90:
                c += 32
            crc = MixReader.TS_CRC_TABLE[(crc ^ c) & 0xFF] ^ (crc >> 8)
        return crc & 0xffffffff

    def filename_to_key(self, name: str):

        name = name.upper().replace("/", "\\")

        l = len(name)
        a = l & ~3

        if l & 3:
            name += chr(l - a)
            name += name[a] * (3 - (l & 3))

        return zlib.crc32(name.encode("latin1")) & 0xffffffff

    # ==========================
    # Reader
    # ==========================

    def __init__(self, data: bytes):
        self.data = data
        self.entries = []
        self.hash_map = {}
        self.parse()

    def _is_new_format(self):
        """判断是否为 RA/TS 新格式 MIX (带 flags 字段)"""
        # 新格式的前两个字节为 0x0000，后两个字节为 flags
        # flags 只有 bit 0 (checksum) 和 bit 1 (encrypted) 有意义
        first_word = self.read_u16(self.data, 0)
        return first_word == 0

    def parse(self):

        if self._is_new_format():
            # RA/TS 新格式: [0x0000:2][flags:2] + ...
            flags = self.read_u16(self.data, 2)
            is_encrypted = bool(flags & 0x02)

            if is_encrypted:
                # 加密 MIX: [0x0000:2][flags:2] + key_source(80) + encrypted_header
                key_source = self.data[4:84]
                bf_key = _get_blowfish_key(key_source)
                bf = _BlowfishWW(bf_key)

                enc_start = 84
                # 先解密第一个 8 字节块获取 c_files 和 body_size
                first_block = bf.decipher(self.data[enc_start:enc_start + 8])
                count = self.read_u16(first_block, 0)
                body_size = self.read_u32(first_block, 2)

                # 计算需要解密的总大小 (header + index，向上取整到 8 字节)
                total_header_size = 6 + count * self.INDEX_ENTRY_SIZE
                enc_size = (total_header_size + 7) & ~7
                dec_header = bf.decipher(self.data[enc_start:enc_start + enc_size])

                body_offset = enc_start + enc_size

                for i in range(count):
                    off = 6 + i * self.INDEX_ENTRY_SIZE
                    h = self.read_u32(dec_header, off)
                    o = self.read_u32(dec_header, off + 4) + body_offset
                    s = self.read_u32(dec_header, off + 8)
                    entry = self.Entry(h, o, s)
                    self.entries.append(entry)
                    self.hash_map[h] = entry
            else:
                # 未加密 RA/TS MIX: [0x0000:2][flags:2] + header(6) + index
                count = self.read_u16(self.data, 4)
                index_offset = 10
                body_offset = index_offset + count * self.INDEX_ENTRY_SIZE

                for i in range(count):
                    off = index_offset + i * self.INDEX_ENTRY_SIZE
                    h = self.read_u32(self.data, off)
                    o = self.read_u32(self.data, off + 4) + body_offset
                    s = self.read_u32(self.data, off + 8)
                    entry = self.Entry(h, o, s)
                    self.entries.append(entry)
                    self.hash_map[h] = entry
        else:
            # TD/旧格式 MIX (无 flags): c_files(2) + body_size(4) + index
            count = self.read_u16(self.data, 0)
            index_offset = 6
            body_offset = index_offset + count * self.INDEX_ENTRY_SIZE

            for i in range(count):
                off = index_offset + i * self.INDEX_ENTRY_SIZE
                h = self.read_u32(self.data, off)
                o = self.read_u32(self.data, off + 4) + body_offset
                s = self.read_u32(self.data, off + 8)
                entry = self.Entry(h, o, s)
                self.entries.append(entry)
                self.hash_map[h] = entry

    def findini_write(self, name):
        key = self.filename_to_key(name)
        entry = self.hash_map[key]
        with open(f'{name}', 'wb') as f:
            f.write(self.read(entry))
        # info = self.read(entry).decode('utf-8')
        # return info
    
    def findini(self, name):
        key = self.filename_to_key(name)
        entry = self.hash_map[key]

        info = self.read(entry).decode("utf-8", errors="ignore")

        result = {}
        current_section = None

        for line in info.splitlines():
            line = line.strip()

            if not line:
                continue

            if line.startswith(";"):
                continue
            
            if ";" in line:
                line = line.split(";", 1)[0].strip()

            if not line:
                continue

            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip()
                section = section.lower()
                result[section] = {}
                current_section = result[section]
                continue

            if "=" in line and current_section is not None:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip()
                k = k.lower()
                v = v.lower()
                current_section[k] = v

        return result

    def findcsf(self, name):
    # 定义小端序下的标识符（Bytes类型，直接比对原始二进制）
        
        CSF_LABEL = 0x4C42414C
        CSF_STRING = 0x53545220
        CSF_STRING_W = 0x53545257

        ID_CSF_TAG   = b' FSC'  # 对应 0x43534620 的小端序排列
        ID_LABEL_TAG = b' LBL'  # 对应 'LBL '
        ID_STR_TAG   = b' RTS'  # 对应 'STR '
        ID_STRW_TAG  = b'WRTS'  # 对应 'STRW'

        key = self.filename_to_key(name)
        entry = self.hash_map[key]
        info = self.data[entry.offset: entry.offset + entry.size]

        labels = {}

        f = io.BytesIO(info)
            # 1. 读取 Header (24 字节)
        header_data = f.read(24)
        if len(header_data) < 24:
            return None
        
        # 使用 < (小端序) 解析
        # 格式: 4s (标识符), I (flags1), I (count1), I (count2), I (zero), I (flags2)
        header = struct.unpack('<4sIIIII', header_data)
        
        # 校验 ID
        if header[0] != ID_CSF_TAG: 
            raise ValueError(f"无效的 CSF 标识符: {header[0]}")

        label_count = header[2]
        for k in range(label_count):
            # 2. 读取 Label 标识
            lbl_tag = f.read(4)
            if lbl_tag != ID_LABEL_TAG:
                continue
            
            # 3. 读取 Label 属性
            label_flags = struct.unpack('<I', f.read(4))[0]
            
            # 读取 Label 名称 (长度 + 内容)
            name_len = struct.unpack('<I', f.read(4))[0]
            # 根据 C++ 逻辑：to_lower_copy，这里转为小写
            label_name = f.read(name_len).decode('ascii') # .lower()
            label_name = label_name.lower()
            if label_flags & 1:
                # 4. 读取 String 标识 (STR 或 STRW)
                str_tag = f.read(4)
                
                # 读取 Value (WString 类型: 长度 + 内容)
                val_len = struct.unpack('<I', f.read(4))[0]
                val_data = f.read(val_len * 2)
                
                # 解密：逐字节取反 (NOT)
                # 在 Python 中对 0-255 的字节取反等同于与 0xFF 异或
                decrypted_val = bytearray(b ^ 0xFF for b in val_data)
                value = decrypted_val.decode('utf-16-le')
                
                extra_value = ""
                # 如果是 STRW，则后面还有一个额外的 String
                if str_tag == ID_STRW_TAG:
                    ex_len = struct.unpack('<I', f.read(4))[0]
                    extra_value = f.read(ex_len)
                
                labels[label_name] = {
                    "text": value,
                    "extra": extra_value
                }
            else:
                # 对应 C++: set_value(name, wstring(), string())
                labels[label_name] = {"text": "", "extra": ""}
        return labels

    def findmix(self, name: str):
        """从当前 mix 中提取嵌套的子 mix 文件，返回一个新的 MixReader 实例"""
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        sub_data = self.data[entry.offset: entry.offset + entry.size]
        return MixReader(sub_data)

    def read(self, entry):

        return self.data[entry.offset:entry.offset + entry.size]

    def extract_all(self, outdir):

        Path(outdir).mkdir(exist_ok=True)

        for e in self.entries:

            name = f"{e.hash:08X}.bin"

            with open(Path(outdir) / name, "wb") as f:
                f.write(self.read(e))
    
    def search_someone(self, outdir):

        Path(outdir).mkdir(exist_ok=True)
        
        for e in self.entries:

            name = f"{e.hash:08X}.bin"

            with open(Path(outdir) / name, "wb") as f:
                f.write(self.read(e))
    
    def findshp_fromfile(self, name: str):
        with open(name, 'rb') as f:
            shp = f.read()

        if len(shp) < 10:
            return None

        if self.read_u16(shp, 0) == 0:
            cx = self.read_u16(shp, 2)
            cy = self.read_u16(shp, 4)
            # for k in range(0, len(shp), 2):
                # print(self.read_u16(shp, k))
                # if k > 40:
                #     break
            c_images = self.read_u16(shp, 6)
        else:
            c_images = self.read_u16(shp, 0)
            cx = self.read_u16(shp, 6)
            cy = self.read_u16(shp, 8)

        index_offset = 28
        index = []

        for i in range(c_images):

            o = index_offset + i * 8

            if o + 8 > len(shp):
                break

            v = self.read_u32(shp, o)

            offset = v & 0x0FFFFFFF
            fmt = (v >> 28) & 0xF

            ref = self.read_u32(shp, o + 4)
            index.append((offset, ref, fmt))

        # print("c_images =", c_images)
        # print("index count =", len(index))

        frames = []
        size = cx * cy
        

        for i in range(c_images):

            offset, ref, fmt = index[i]

            if i + 1 < len(index):
                next_offset = index[i + 1][0]
            else:
                next_offset = len(shp)

            if offset >= len(shp):
                continue

            if next_offset > len(shp):
                next_offset = len(shp)

            frame_data = shp[offset:]

            img = bytearray(size)

            if fmt == 1:
                self.decode80(frame_data, img)

            elif fmt == 2:

                ref_frame = None

                for j in range(i):
                    if index[j][0] == ref:
                        ref_frame = frames[j]
                        break

                if ref_frame is not None:
                    img[:] = ref_frame

                self.decode40(frame_data, img)

            else:
                img[:len(frame_data)] = frame_data[:size]

            frames.append(bytes(img))

        return {
            "width": cx,
            "height": cy,
            "frames": frames
        }
    

    def findshp(self, name: str):
        key = self.filename_to_key(name)
        # print(hex(key))

        entry = self.hash_map.get(key)
        if not entry:
            return None

        shp = self.data[entry.offset: entry.offset + entry.size]

        if len(shp) < 10:
            return None

        if self.read_u16(shp, 0) == 0:
            cx = self.read_u16(shp, 2)
            cy = self.read_u16(shp, 4)
            # for k in range(0, len(shp), 2):
                # print(self.read_u16(shp, k))
                # if k > 40:
                #     break
            c_images = self.read_u16(shp, 6)
        else:
            c_images = self.read_u16(shp, 0)
            cx = self.read_u16(shp, 6)
            cy = self.read_u16(shp, 8)

        index_offset = 28
        index = []

        for i in range(c_images):

            o = index_offset + i * 8

            if o + 8 > len(shp):
                break

            v = self.read_u32(shp, o)

            offset = v & 0x0FFFFFFF
            fmt = (v >> 28) & 0xF

            ref = self.read_u32(shp, o + 4)
            index.append((offset, ref, fmt))

        # print("c_images =", c_images)
        # print("index count =", len(index))

        frames = []
        size = cx * cy
        

        for i in range(c_images):

            offset, ref, fmt = index[i]

            if i + 1 < len(index):
                next_offset = index[i + 1][0]
            else:
                next_offset = len(shp)

            if offset >= len(shp):
                continue

            if next_offset > len(shp):
                next_offset = len(shp)

            frame_data = shp[offset:]

            img = bytearray(size)

            if fmt == 1:
                self.decode80(frame_data, img)

            elif fmt == 2:

                ref_frame = None

                for j in range(i):
                    if index[j][0] == ref:
                        ref_frame = frames[j]
                        break

                if ref_frame is not None:
                    img[:] = ref_frame

                self.decode40(frame_data, img)

            else:
                img[:len(frame_data)] = frame_data[:size]

            frames.append(bytes(img))

        return {
            "width": cx,
            "height": cy,
            "frames": frames
        }

    # ==========================
    # 新格式 SHP 解析（步兵序列 / 多帧动画）
    # ==========================

    @staticmethod
    def _decode_rle_ra2(data: bytes, offset: int, width: int, height: int):
        """解码 RA2 魔改 RLE 压缩的帧数据
        
        与标准 RLE 的区别:
          1. 按行编码, 每行开头有 row_length (u16 LE) 表示该行总字节数 (含自身 2 字节)
          2. RLE 规则: 0x00 后跟 count 表示 count 个透明(0)像素, 其他字节为调色板索引
          3. 行末尾的 0 可省略, 不足 width 的部分用 0 补齐
        
        参数:
          data: 完整文件/数据块
          offset: 帧数据的起始偏移
          width: 帧宽度
          height: 帧高度
        返回:
          list: 像素列表, 长度 = width * height
        """
        pixels = []
        pos = offset

        for _ in range(height):
            line_buffer = []

            # 读取该行的总长度 (包含这 2 字节自身)
            row_length = struct.unpack_from('<H', data, pos)[0]
            current_byte_index = 2

            while current_byte_index < row_length:
                control_byte = data[pos + current_byte_index]
                current_byte_index += 1

                if control_byte == 0x00:
                    # 透明像素: 下一个字节是透明像素数量
                    if current_byte_index < row_length:
                        transparent_count = data[pos + current_byte_index]
                        current_byte_index += 1
                        line_buffer.extend([0] * transparent_count)
                    else:
                        break
                else:
                    # 普通像素: 直接作为调色板索引
                    line_buffer.append(control_byte)

            # 行末尾的 0 可省略, 不足 width 的部分用 0 补齐
            for col_idx in range(width):
                if col_idx < len(line_buffer):
                    pixels.append(line_buffer[col_idx])
                else:
                    pixels.append(0)

            # 移动到下一行
            pos += row_length

        return pixels

    def _parse_shp_newformat(self, shp_data: bytes):
        """解析新格式 SHP 文件（步兵序列 / 多帧动画）
        
        新格式 SHP 文件结构:
          画布帧 (8 字节): [reserved:2][canvas_w:2][canvas_h:2][num_frames:2]
          动画帧索引 (每帧 24 字节):
            [x:2][y:2][w:2][h:2][flags:1][reserved1:3][color:4][reserved2:4][offset:4]
          数据帧 (变长像素数据)
        
        参数:
          shp_data: SHP 文件的原始二进制数据
        返回:
          dict: {
              'canvas_width': int,
              'canvas_height': int,
              'frames': [
                  {'x': int, 'y': int, 'width': int, 'height': int, 'pixels': bytes},
                  ...  # 空帧不包含在内
              ]
          }
          解析失败返回 None
        """
        if len(shp_data) < 8:
            return None

        # 解析画布帧 (ShpHeader)
        reserved, canvas_w, canvas_h, num_frames = struct.unpack_from('<4H', shp_data, 0)

        index_start = 8
        expected_index_end = index_start + num_frames * 24
        if expected_index_end > len(shp_data):
            return None

        # 解析动画帧索引表
        frame_infos = []
        for i in range(num_frames):
            base = index_start + i * 24
            x, y, w, h = struct.unpack_from('<4H', shp_data, base)
            flags = shp_data[base + 8]
            offset = struct.unpack_from('<I', shp_data, base + 20)[0]
            frame_infos.append({
                'index': i,
                'x': x, 'y': y,
                'w': w, 'h': h,
                'flags': flags,
                'offset': offset,
            })

        # 提取每帧的像素数据
        frames = []
        for frame in frame_infos:
            x, y, w, h = frame['x'], frame['y'], frame['w'], frame['h']
            flags = frame['flags']
            offset = frame['offset']

            # 空帧判断: offset=0 或 宽高为 0
            if offset == 0 or w == 0 or h == 0:
                frames.append(None)
                continue

            try:
                pixel_count = w * h
                is_rle = (flags & 0x02) != 0

                if not is_rle:
                    # 索引帧: 直接读取 w*h 字节的调色板索引
                    pixels = list(shp_data[offset:offset + pixel_count])
                    if len(pixels) < pixel_count:
                        pixels.extend([0] * (pixel_count - len(pixels)))
                else:
                    # RLE帧: 使用 RA2 魔改 RLE 解压
                    pixels = self._decode_rle_ra2(shp_data, offset, w, h)

                frames.append({
                    'x': x,
                    'y': y,
                    'width': w,
                    'height': h,
                    'pixels': bytes(pixels),
                })
            except Exception:
                frames.append(None)

        return {
            'canvas_width': canvas_w,
            'canvas_height': canvas_h,
            'frames': frames,
        }

    def find_shplist(self, name: str):
        """从 MIX 中提取新格式 SHP 文件（步兵序列 / 多帧动画）
        
        与 findshp 的区别:
          - findshp 用于旧格式 SHP（图标类，8字节帧索引，decode80/decode40 解压）
          - find_shplist 用于新格式 SHP（步兵序列等多帧动画，24字节帧索引，RLE 压缩）
        
        参数:
          name: SHP 文件名（如 'e1.shp'）
        返回:
          dict: {
              'canvas_width': int,       # 画布宽度
              'canvas_height': int,      # 画布高度
              'frames': [                # 帧列表（空帧为 None）
                  {'x': int, 'y': int, 'width': int, 'height': int, 'pixels': bytes} | None,
                  ...
              ]
          }
          找不到文件或解析失败返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None

        shp_data = self.data[entry.offset: entry.offset + entry.size]
        return self._parse_shp_newformat(shp_data)

    def find_shplist_fromfile(self, name: str):
        """从外部文件读取新格式 SHP 文件（步兵序列 / 多帧动画）
        
        参数:
          name: SHP 文件路径
        返回:
          与 find_shplist 相同的字典结构，解析失败返回 None
        """
        with open(name, 'rb') as f:
            shp_data = f.read()
        return self._parse_shp_newformat(shp_data)

    # ==========================
    # VXL 体素文件解析
    # ==========================

    @staticmethod
    def _parse_vxl(vxl_data: bytes):
        """解析 VXL (Voxel Animation) 文件
        
        VXL 是 Westwood 的体素模型格式，用于红警2/尤里的复仇中的3D单位模型。
        
        文件结构:
          Header (34 bytes):
            - filetype[16]: 文件标识 "Voxel Animation"
            - unknown[4]: 未知字段 (通常为 1)
            - num_limbs[4]: 肢体数量
            - num_limbs2[4]: 肢体数量 (重复)
            - body_size[4]: Body 区域总字节数
            - start_palette_remap[1]: 调色板重映射起始索引
            - end_palette_remap[1]: 调色板重映射结束索引
          Palette (768 bytes): 256 色 RGB 调色板 (每色 3 字节)
          Limb Headers (28 bytes each):
            - name[16]: 肢体名称
            - limb_number[4]: 肢体编号
            - unknown1[4], unknown2[4]
          Limb Bodies (body_size bytes): 体素数据
            - 每个 limb 包含 span_start[n*4] + span_end[n*4] + span_data[...]
            - n = x_size * y_size (列数)
            - span_start[i] = -1 表示空列
            - 每列的 span 数据由多个段组成: z_skip[1] + count[1] + count_dup[1] + voxels[count*2]
            - 每个体素: color_index[1] + normal_index[1]
          Limb Tailers (92 bytes each):
            - span_start_off[4]: span_start 数组相对于 body 的偏移
            - span_end_off[4]: span_end 数组相对于 body 的偏移
            - span_data_off[4]: span_data 相对于 body 的偏移
            - scale[4]: 缩放因子 (float)
            - transform[48]: 3x4 变换矩阵 (12 个 float)
            - min_bounds[12]: 最小包围盒 (3 个 float)
            - max_bounds[12]: 最大包围盒 (3 个 float)
            - x_size[1], y_size[1], z_size[1]: 体素网格尺寸
            - norm_type[1]: 法线类型 (2=TS 36法线, 4=RA2 244法线)
        
        参数:
          vxl_data: VXL 文件的原始二进制数据
        返回:
          dict: {
              'filetype': str,
              'num_limbs': int,
              'body_size': int,
              'start_palette_remap': int,
              'end_palette_remap': int,
              'palette': [(r,g,b), ...],  # 256 色
              'limbs': [
                  {
                      'name': str,
                      'limb_number': int,
                      'x_size': int, 'y_size': int, 'z_size': int,
                      'scale': float,
                      'norm_type': int,
                      'transform': [float*12],
                      'min_bounds': [float*3],
                      'max_bounds': [float*3],
                      'voxels': {
                          (x, y): [  # 每列的体素列表
                              {'z': int, 'color': int, 'normal': int},
                              ...
                          ],
                          ...
                      }
                  },
                  ...
              ]
          }
          解析失败返回 None
        """
        if len(vxl_data) < 34:
            return None

        # ========== Header (34 bytes) ==========
        filetype = vxl_data[0:16].split(b'\x00')[0].decode('ascii', errors='replace')
        if filetype != 'Voxel Animation':
            return None

        unknown = struct.unpack_from('<I', vxl_data, 16)[0]
        num_limbs = struct.unpack_from('<I', vxl_data, 20)[0]
        num_limbs2 = struct.unpack_from('<I', vxl_data, 24)[0]
        body_size = struct.unpack_from('<I', vxl_data, 28)[0]
        start_palette_remap = vxl_data[32]
        end_palette_remap = vxl_data[33]

        # ========== Palette (768 bytes) ==========
        pal_offset = 34
        if len(vxl_data) < pal_offset + 768:
            return None

        palette = []
        for i in range(256):
            r = vxl_data[pal_offset + i * 3]
            g = vxl_data[pal_offset + i * 3 + 1]
            b = vxl_data[pal_offset + i * 3 + 2]
            palette.append((r, g, b))

        # ========== Limb Headers (28 bytes each) ==========
        lh_offset = pal_offset + 768
        if len(vxl_data) < lh_offset + num_limbs * 28:
            return None

        limb_headers = []
        for i in range(num_limbs):
            off = lh_offset + i * 28
            name = vxl_data[off:off + 16].split(b'\x00')[0].decode('ascii', errors='replace')
            limb_number = struct.unpack_from('<I', vxl_data, off + 16)[0]
            unk1 = struct.unpack_from('<I', vxl_data, off + 20)[0]
            unk2 = struct.unpack_from('<I', vxl_data, off + 24)[0]
            limb_headers.append({
                'name': name,
                'limb_number': limb_number,
                'unk1': unk1,
                'unk2': unk2,
            })

        # ========== Body 区域 ==========
        body_offset = lh_offset + num_limbs * 28

        # ========== Limb Tailers (92 bytes each, 在文件末尾) ==========
        tailer_size = 92
        tailer_start = len(vxl_data) - num_limbs * tailer_size
        if tailer_start < body_offset:
            return None

        limbs = []
        for i in range(num_limbs):
            t_off = tailer_start + i * tailer_size

            span_start_off = struct.unpack_from('<I', vxl_data, t_off)[0]
            span_end_off = struct.unpack_from('<I', vxl_data, t_off + 4)[0]
            span_data_off = struct.unpack_from('<I', vxl_data, t_off + 8)[0]
            scale = struct.unpack_from('<f', vxl_data, t_off + 12)[0]
            transform = list(struct.unpack_from('<12f', vxl_data, t_off + 16))
            min_bounds = list(struct.unpack_from('<3f', vxl_data, t_off + 64))
            max_bounds = list(struct.unpack_from('<3f', vxl_data, t_off + 76))
            x_size = vxl_data[t_off + 88]
            y_size = vxl_data[t_off + 89]
            z_size = vxl_data[t_off + 90]
            norm_type = vxl_data[t_off + 91]

            n_spans = x_size * y_size

            # span_start/end/data 的绝对偏移
            ss_abs = body_offset + span_start_off
            se_abs = body_offset + span_end_off
            sd_abs = body_offset + span_data_off

            # 解析每列的体素数据
            voxels = {}
            for j in range(n_spans):
                s_start = struct.unpack_from('<i', vxl_data, ss_abs + j * 4)[0]
                s_end = struct.unpack_from('<i', vxl_data, se_abs + j * 4)[0]
                if s_start == -1:
                    continue  # 空列

                col_x = j % x_size
                col_y = j // x_size
                col_voxels = []

                pos = sd_abs + s_start
                end_pos = sd_abs + s_end
                z = 0

                while pos <= end_pos:
                    z_skip = vxl_data[pos]; pos += 1
                    num_voxels = vxl_data[pos]; pos += 1

                    z += z_skip

                    for v in range(num_voxels):
                        color_index = vxl_data[pos]; pos += 1
                        normal_index = vxl_data[pos]; pos += 1
                        col_voxels.append({
                            'z': z,
                            'color': color_index,
                            'normal': normal_index,
                        })
                        z += 1

                    pos += 1  # numVoxels2（冗余校验字段，跳过）

                if col_voxels:
                    voxels[(col_x, col_y)] = col_voxels

            limb = {
                'name': limb_headers[i]['name'],
                'limb_number': limb_headers[i]['limb_number'],
                'x_size': x_size,
                'y_size': y_size,
                'z_size': z_size,
                'scale': scale,
                'norm_type': norm_type,
                'transform': transform,
                'min_bounds': min_bounds,
                'max_bounds': max_bounds,
                'voxels': voxels,
            }
            limbs.append(limb)

        return {
            'filetype': filetype,
            'num_limbs': num_limbs,
            'body_size': body_size,
            'start_palette_remap': start_palette_remap,
            'end_palette_remap': end_palette_remap,
            'palette': palette,
            'limbs': limbs,
        }

    def findvxl(self, name: str):
        """从 MIX 中提取并解析 VXL 体素模型文件
        
        参数:
          name: VXL 文件名（如 'ukltnk.vxl'）
        返回:
          dict: VXL 解析结果（结构见 _parse_vxl 文档），找不到或解析失败返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        vxl_data = self.data[entry.offset: entry.offset + entry.size]
        return self._parse_vxl(vxl_data)

    def findvxl_fromfile(self, name: str):
        """从外部文件读取并解析 VXL 体素模型文件
        
        参数:
          name: VXL 文件路径
        返回:
          dict: VXL 解析结果（结构见 _parse_vxl 文档），解析失败返回 None
        """
        with open(name, 'rb') as f:
            vxl_data = f.read()
        return self._parse_vxl(vxl_data)

    @staticmethod
    def _parse_hva(hva_data: bytes):
        """解析 HVA (Hierarchical Voxel Animation) 文件
        
        HVA 文件包含 VXL 模型的动画变换矩阵，定义每个 limb 在每一帧的位置和旋转。
        
        文件结构:
          - signature[16]: 文件标识
          - frame_count[4]: 帧数
          - section_count[4]: 段数（对应 VXL 的 limb 数量）
          - section_names[section_count * 16]: 段名称
          - matrices[frame_count * section_count * 48]: 3x4 变换矩阵 (12 个 float)
        
        参数:
          hva_data: HVA 文件的原始二进制数据
        返回:
          dict: {
              'frame_count': int,
              'section_count': int,
              'matrices': [  # matrices[frame][section] = 3x4 矩阵
                  [  # 每帧
                      [[float*4], [float*4], [float*4]],  # 每个 section 的 3x4 矩阵
                      ...
                  ],
                  ...
              ]
          }
          解析失败返回 None
        """
        if hva_data is None or len(hva_data) < 24:
            return None

        offset = 16  # 跳过 signature
        frame_count = struct.unpack_from('<I', hva_data, offset)[0]; offset += 4
        section_count = struct.unpack_from('<I', hva_data, offset)[0]; offset += 4

        if frame_count == 0 or section_count == 0:
            return None

        # 跳过 section names
        offset += section_count * 16

        # 读取矩阵
        matrices = []
        for f_idx in range(frame_count):
            frame_matrices = []
            for s_idx in range(section_count):
                if offset + 48 > len(hva_data):
                    return None
                vals = struct.unpack_from('<12f', hva_data, offset)
                mat = [
                    [vals[0], vals[1], vals[2], vals[3]],
                    [vals[4], vals[5], vals[6], vals[7]],
                    [vals[8], vals[9], vals[10], vals[11]],
                ]
                frame_matrices.append(mat)
                offset += 48
            matrices.append(frame_matrices)

        return {
            'frame_count': frame_count,
            'section_count': section_count,
            'matrices': matrices,
        }

    def findhva(self, name: str):
        """从 MIX 中提取并解析 HVA 动画文件
        
        参数:
          name: HVA 文件名（如 'ukltnk.hva'）
        返回:
          dict: HVA 解析结果（结构见 _parse_hva 文档），找不到或解析失败返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        hva_data = self.data[entry.offset: entry.offset + entry.size]
        return self._parse_hva(hva_data)

    @staticmethod
    def findhva_fromfile(path: str):
        """从外部文件读取并解析 HVA 动画文件
        
        参数:
          path: HVA 文件路径
        返回:
          dict: HVA 解析结果（结构见 _parse_hva 文档），解析失败返回 None
        """
        if not os.path.exists(path):
            return None
        with open(path, 'rb') as f:
            hva_data = f.read()
        return MixReader._parse_hva(hva_data)

    def extract_raw(self, name: str):
        """从 MIX 中提取文件的原始二进制数据
        
        参数:
          name: 文件名
        返回:
          bytes: 原始二进制数据，找不到返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        return self.data[entry.offset: entry.offset + entry.size]

    # ============================================================
    # C 库渲染器 - 高性能 VXL 渲染 (preload + render_tank_fast)
    # ============================================================
    _c_lib = None           # C 共享库实例（类级别缓存）
    _c_lib_loaded = False   # 是否已尝试加载
    _c_preloaded = False    # 是否已预加载数据

    @classmethod
    def _load_c_library(cls):
        """加载 C 共享库（仅加载一次）"""
        if cls._c_lib_loaded:
            return cls._c_lib
        cls._c_lib_loaded = True

        import platform
        import subprocess
        import logging

        # 确定 C 源文件和共享库路径
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # C 源文件在项目根目录
        project_root = os.path.abspath(os.path.join(base_dir, '..', '..'))
        c_file = os.path.join(project_root, 'vxl_renderer.c')

        if not os.path.exists(c_file):
            logging.warning(f'C 渲染器源文件不存在: {c_file}')
            return None

        is_windows = platform.system() == 'Windows'
        if is_windows:
            so_file = os.path.join(project_root, 'vxl_renderer.dll')
            compile_cmd = ['gcc', '-shared', '-O2', '-o', so_file, c_file, '-lm']
        else:
            so_file = os.path.join(project_root, 'libvxl_renderer.so')
            compile_cmd = ['gcc', '-shared', '-fPIC', '-O2', '-o', so_file, c_file, '-lm']

        # 检查是否需要编译
        need_compile = not os.path.exists(so_file)
        if not need_compile:
            if os.path.getmtime(c_file) > os.path.getmtime(so_file):
                need_compile = True

        if need_compile:
            try:
                result = subprocess.run(compile_cmd, capture_output=True, text=True)
                if result.returncode != 0:
                    logging.warning(f'C 渲染器编译失败: {result.stderr}')
                    return None
            except FileNotFoundError:
                logging.warning('未找到 gcc 编译器，无法编译 C 渲染器')
                return None

        try:
            lib = ctypes.CDLL(so_file)

            # preload_tank
            lib.preload_tank.argtypes = [
                ctypes.c_char_p, ctypes.c_char_p,  # body_vxl, body_hva
                ctypes.c_char_p, ctypes.c_char_p,  # tur_vxl, tur_hva
                ctypes.c_char_p, ctypes.c_char_p,  # barl_vxl, barl_hva
                ctypes.c_char_p, ctypes.c_char_p,  # pal, vpl
            ]
            lib.preload_tank.restype = ctypes.c_int

            # render_tank_fast
            lib.render_tank_fast.argtypes = [
                ctypes.c_float, ctypes.c_float, ctypes.c_int,
                ctypes.POINTER(ctypes.c_uint8),
            ]
            lib.render_tank_fast.restype = None

            cls._c_lib = lib
            return lib
        except Exception as e:
            logging.warning(f'加载 C 渲染器失败: {e}')
            return None

    @classmethod
    def preload_vxl_files(cls, body_vxl_path, body_hva_path,
                          tur_vxl_path, tur_hva_path,
                          barl_vxl_path='', barl_hva_path='',
                          pal_path='', vpl_path=''):
        """预加载所有 VXL/HVA/PAL/VPL 文件到 C 库（只需调用一次）

        参数:
          body_vxl_path: 车身 VXL 文件路径
          body_hva_path: 车身 HVA 文件路径
          tur_vxl_path:  炮塔 VXL 文件路径
          tur_hva_path:  炮塔 HVA 文件路径
          barl_vxl_path: 炮管 VXL 文件路径（可选，空字符串表示无炮管）
          barl_hva_path: 炮管 HVA 文件路径（可选，空字符串表示无炮管）
          pal_path:      PAL 调色板文件路径
          vpl_path:      VPL 光照表文件路径

        返回:
          bool: 是否成功
        """
        lib = cls._load_c_library()
        if lib is None:
            return False

        def _encode(p):
            return p.encode('utf-8') if isinstance(p, str) else p

        ret = lib.preload_tank(
            _encode(body_vxl_path), _encode(body_hva_path),
            _encode(tur_vxl_path), _encode(tur_hva_path),
            _encode(barl_vxl_path), _encode(barl_hva_path),
            _encode(pal_path), _encode(vpl_path),
        )
        cls._c_preloaded = (ret == 1)
        return cls._c_preloaded

    @classmethod
    def render_vxl_fast(cls, rotation_deg=0.0, turret_rotation_deg=0.0,
                        frame=0, canvas_size=256):
        """使用预加载的 C 库数据快速渲染 VXL

        必须先调用 preload_vxl_files() 预加载数据。

        参数:
          rotation_deg:         车身旋转角度（度）
          turret_rotation_deg:  炮塔相对车身的旋转角度（度）
          frame:                HVA 动画帧索引
          canvas_size:          画布尺寸（当前固定 256）

        返回:
          PIL.Image (RGBA)，渲染失败返回 None
        """
        import math

        if not cls._c_preloaded or cls._c_lib is None:
            return None

        rotation_rad = math.radians(rotation_deg)
        turret_rotation_rad = math.radians(turret_rotation_deg)

        buf_size = 256 * 256 * 4
        output_buf = (ctypes.c_uint8 * buf_size)()

        cls._c_lib.render_tank_fast(
            ctypes.c_float(rotation_rad),
            ctypes.c_float(turret_rotation_rad),
            frame,
            output_buf,
        )

        # 将 RGBA 缓冲区转为 numpy 数组
        rgba = np.frombuffer(output_buf, dtype=np.uint8).reshape(256, 256, 4).copy()

        # 裁剪透明区域
        bg_r, bg_g, bg_b = rgba[0, 0, 0], rgba[0, 0, 1], rgba[0, 0, 2]
        bg_color_arr = np.array([bg_r, bg_g, bg_b, 255], dtype=np.uint8)
        mask = np.any(rgba != bg_color_arr, axis=2)

        if not np.any(mask):
            return None

        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]

        pad = 4
        rmin = max(0, rmin - pad)
        rmax = min(255, rmax + pad)
        cmin = max(0, cmin - pad)
        cmax = min(255, cmax + pad)

        cropped = rgba[rmin:rmax+1, cmin:cmax+1].copy()
        bg_mask = np.all(cropped[:, :, :3] == [bg_r, bg_g, bg_b], axis=2)
        cropped[bg_mask, 3] = 0

        return Image.fromarray(cropped, 'RGBA')

    @staticmethod
    def render_vxl(vxl_result, limb_index='all',
                   canvas_size=256, frame=0,
                   remap_color=None, light_dir=None,
                   rotation_deg=0.0,
                   hva_result=None,
                   extra_vxls=None, pal_path=None, vpl_path=None,
                   # 以下参数保留兼容性但不再使用
                   azimuth=None, elevation=None, scale=None,
                   bg_color=None, ambient=None, diffuse=None,
                   outline=None, external_palette=None, external_vpl=None):
        """将 VXL 体素模型渲染为 2D 图像

        完全按照官方 vxl-renderer-master (gdi.cpp / shaders.hlsl) 实现：
        - 官方等距投影公式
        - 深度缓冲（Z-buffer）
        - VPL 法线查找表光照
        - HSV 阵营色重映射
        - 背面剔除

        支持多个 VXL 文件合并渲染（如车身+炮塔）。

        参数:
          vxl_result: _parse_vxl / findvxl / findvxl_fromfile 返回的字典（主体）
          limb_index: 要渲染的肢体索引，默认 'all' 渲染所有肢体。
                      设为整数可只渲染指定肢体
          canvas_size: 画布尺寸（正方形），默认 256
          frame:      HVA 动画帧索引，默认 0
          remap_color: 阵营色 (R, G, B)，范围 0-255。
                      也支持预设字符串: 'red'/'blue'/'green'/'yellow'/'orange'/'purple'
                      默认 None 不进行阵营色重映射
          light_dir:  光照方向向量 (x, y, z)，默认使用官方值 (0.2013022, 0.9101138, -0.3621709)
          rotation_deg: 绕 Z 轴旋转角度（度），默认 0.0
          hva_result: 主体 VXL 对应的 HVA 动画数据（findhva 返回的字典）。
                      HVA 包含每个 limb 的变换矩阵（位置、旋转），对于多部件渲染至关重要。
                      如果为 None，则使用 VXL tailer 中的内嵌矩阵。
          extra_vxls: 额外的 VXL 结果列表，用于合并渲染多个部件（如炮塔）。
                      格式: [(vxl_result2, hva_result2), ...] 或 [vxl_result2, ...]
                      每个元素可以是:
                        - (vxl_result, hva_result) 元组：VXL + HVA 数据
                        - (vxl_result, hva_result, limb_index) 元组：指定 limb
                        - vxl_result 字典：无 HVA，使用 VXL 内嵌矩阵
          pal_path:   unittem.pal 文件路径（推荐显式指定）
          vpl_path:   voxels.vpl 文件路径（推荐显式指定）
        返回:
          PIL.Image (RGBA)，渲染失败返回 None
        """
        import math
        import os
        import logging

        if vxl_result is None:
            return None

        # ============================================================
        # 官方 256 个法线向量（来自 normals.h）
        # ============================================================
        _GAME_NORMALS = [
            (0.526578, -0.359621, -0.770317), (0.150482, 0.435984, 0.887284),
            (0.414195, 0.738255, -0.532374), (0.075152, 0.916249, -0.393498),
            (-0.316149, 0.930736, -0.183793), (-0.773819, 0.623334, -0.11251),
            (-0.900842, 0.428537, -0.069568), (-0.998942, -0.010971, 0.044665),
            (-0.979761, -0.15767, -0.123324), (-0.911274, -0.362371, -0.19562),
            (-0.624069, -0.720941, -0.301301), (-0.310173, -0.809345, -0.498752),
            (0.146613, -0.815819, -0.559414), (-0.716516, -0.694356, -0.066888),
            (0.503972, -0.114202, -0.856137), (0.455491, 0.872627, -0.176211),
            (-0.00501, -0.114373, -0.993425), (-0.104675, -0.327701, -0.938965),
            (0.560412, 0.752589, -0.345756), (-0.060576, 0.821628, -0.566796),
            (-0.302341, 0.797007, -0.522847), (-0.671543, 0.67074, -0.314863),
            (-0.778401, -0.128357, 0.614505), (-0.92405, 0.278382, -0.261985),
            (-0.699773, -0.550491, -0.455278), (-0.568248, -0.517189, -0.640008),
            (0.054098, -0.932864, -0.356143), (0.758382, 0.572893, -0.310888),
            (0.00362, 0.305026, -0.952337), (-0.06085, -0.986886, -0.149511),
            (0.63523, 0.045478, -0.770983), (0.521705, 0.241309, -0.818287),
            (0.269404, 0.635425, -0.723641), (0.045676, 0.672754, -0.738455),
            (-0.180511, 0.674657, -0.715719), (-0.397131, 0.63664, -0.661042),
            (-0.552004, 0.472515, -0.687038), (-0.77217, 0.08309, -0.62996),
            (-0.669819, -0.119533, -0.73284), (-0.540455, -0.318444, -0.778782),
            (-0.386135, -0.522789, -0.759994), (-0.261466, -0.688567, -0.676395),
            (-0.019412, -0.696103, -0.71768), (0.303569, -0.481844, -0.821993),
            (0.681939, -0.195129, -0.7049), (-0.244889, -0.116562, -0.962519),
            (0.800759, -0.022979, -0.598546), (-0.370275, 0.095584, -0.923991),
            (-0.330671, -0.326578, -0.88544), (-0.16322, -0.527579, -0.833679),
            (0.12639, -0.313146, -0.941257), (0.349548, -0.272226, -0.896498),
            (0.239918, -0.085825, -0.966992), (0.390845, 0.081537, -0.916838),
            (0.255267, 0.268697, -0.928785), (0.146245, 0.480438, -0.864749),
            (-0.326016, 0.478456, -0.815349), (-0.469682, -0.112519, -0.875636),
            (0.81844, -0.25852, -0.513151), (-0.474318, 0.292238, -0.830433),
            (0.778943, 0.395842, -0.486371), (0.624094, 0.393773, -0.67487),
            (0.740886, 0.203834, -0.639953), (0.480217, 0.565768, -0.670297),
            (0.38093, 0.424535, -0.821378), (-0.093422, 0.501124, -0.860318),
            (-0.236485, 0.296198, -0.925387), (-0.131531, 0.093959, -0.986849),
            (-0.823562, 0.295777, -0.484006), (0.611066, -0.624304, -0.486664),
            (0.069496, -0.52033, -0.851133), (0.226522, -0.664879, -0.711775),
            (0.471308, -0.568904, -0.673957), (0.388425, -0.742624, -0.54556),
            (0.783675, -0.480729, -0.393385), (0.962394, 0.135676, -0.235349),
            (0.876607, 0.172034, -0.449406), (0.633405, 0.589793, -0.500941),
            (0.182276, 0.800658, -0.570721), (0.177003, 0.764134, 0.620297),
            (-0.544016, 0.675515, -0.497721), (-0.679297, 0.286467, -0.675642),
            (-0.590391, 0.091369, -0.801929), (-0.82436, -0.133124, -0.550189),
            (-0.715794, -0.334542, -0.612961), (0.174286, -0.892484, 0.416049),
            (-0.082528, -0.837123, -0.540753), (0.283331, -0.880874, -0.379189),
            (0.675134, -0.426627, -0.601817), (0.84372, -0.512335, -0.160156),
            (0.977304, -0.098556, -0.18752), (0.846295, 0.522672, -0.102947),
            (0.677141, 0.721325, -0.145501), (0.320965, 0.870892, -0.372194),
            (-0.178978, 0.911533, -0.370236), (-0.447169, 0.826701, -0.341474),
            (-0.703203, 0.496328, -0.509081), (-0.977181, 0.063563, -0.202674),
            (-0.87817, -0.412938, 0.241455), (-0.835831, -0.35855, -0.415728),
            (-0.499174, -0.693433, -0.519592), (-0.188789, -0.923753, -0.333225),
            (0.192254, -0.969361, -0.152896), (0.51594, -0.783907, -0.345392),
            (0.905925, -0.300952, -0.297871), (0.991112, -0.127746, 0.037107),
            (0.995135, 0.098424, -0.004383), (0.760123, 0.646277, 0.067367),
            (0.205221, 0.95958, -0.192591), (-0.04275, 0.979513, -0.196791),
            (-0.438017, 0.898927, 0.008492), (-0.821994, 0.480785, -0.305239),
            (-0.899917, 0.08171, -0.428337), (-0.926612, -0.144618, -0.347096),
            (-0.79366, -0.557792, -0.242839), (-0.43135, -0.847779, -0.308558),
            (-0.005492, -0.965, 0.262193), (0.587905, -0.804026, -0.08894),
            (0.699493, -0.667686, -0.254765), (0.889303, 0.359795, -0.282291),
            (0.780972, 0.197037, 0.592672), (0.520121, 0.506696, 0.687557),
            (0.403895, 0.693961, 0.59606), (-0.154983, 0.899236, 0.40909),
            (-0.657338, 0.537168, 0.528543), (-0.746195, 0.334091, 0.575827),
            (-0.624952, -0.049144, 0.779115), (0.318141, -0.254715, 0.913185),
            (-0.555897, 0.405294, 0.725752), (-0.794434, 0.099406, 0.59916),
            (-0.640361, -0.689463, 0.338495), (-0.126713, -0.734095, 0.66712),
            (0.105457, -0.780817, 0.615795), (0.407993, -0.480916, 0.776055),
            (0.695136, -0.54512, 0.468647), (0.973191, -0.006489, 0.229908),
            (0.946894, 0.317509, -0.050799), (0.563583, 0.825612, 0.027183),
            (0.325773, 0.945423, 0.006949), (-0.171821, 0.985097, -0.007815),
            (-0.670441, 0.739939, 0.054769), (-0.822981, 0.554962, 0.121322),
            (-0.966193, 0.117857, 0.229307), (-0.953769, -0.294704, 0.058945),
            (-0.864387, -0.502728, -0.010015), (-0.530609, -0.842006, -0.097366),
            (-0.162618, -0.984075, 0.071772), (0.081447, -0.996011, 0.036439),
            (0.745984, -0.665963, 0.000762), (0.942057, -0.329269, -0.064106),
            (0.939702, -0.28109, 0.194803), (0.771214, 0.55067, 0.319363),
            (0.641348, 0.73069, 0.234021), (0.080682, 0.996691, 0.009879),
            (-0.046725, 0.976643, 0.209725), (-0.531076, 0.821001, 0.209562),
            (-0.695815, 0.65599, 0.292435), (-0.976122, 0.216709, -0.014913),
            (-0.961661, -0.144129, 0.233314), (-0.772084, -0.613647, 0.165299),
            (-0.4496, -0.83606, 0.314426), (-0.3927, -0.914616, 0.096247),
            (0.390589, -0.91947, 0.04489), (0.582529, -0.799198, 0.148127),
            (0.866431, -0.489812, 0.096864), (0.904587, 0.111498, 0.41145),
            (0.953537, 0.23233, 0.191806), (0.497311, 0.770803, 0.398177),
            (0.194066, 0.95632, 0.218611), (0.422876, 0.882276, 0.206797),
            (-0.373797, 0.849566, 0.372174), (-0.534497, 0.714023, 0.4522),
            (-0.881827, 0.23716, 0.407598), (-0.904948, -0.014069, 0.425289),
            (-0.751827, -0.512817, 0.414458), (-0.501015, -0.697917, 0.511758),
            (-0.23519, -0.925923, 0.295555), (0.228983, -0.95394, 0.193819),
            (0.734025, -0.634898, 0.241062), (0.913753, -0.063253, -0.401316),
            (0.905735, -0.161487, 0.391875), (0.85893, 0.342446, 0.380749),
            (0.624486, 0.607581, 0.490777), (0.289264, 0.857479, 0.425508),
            (0.069968, 0.902169, 0.425671), (-0.28618, 0.9407, 0.182165),
            (-0.574013, 0.805119, -0.149309), (0.111258, 0.099718, -0.988776),
            (-0.305393, -0.944228, -0.12316), (-0.601166, -0.789576, 0.123163),
            (-0.290645, -0.81214, 0.505919), (-0.06492, -0.877163, 0.475785),
            (0.408301, -0.862216, 0.299789), (0.566097, -0.725566, 0.391264),
            (0.839364, -0.427387, 0.335869), (0.8189, -0.041305, 0.572448),
            (0.719784, 0.414997, 0.556497), (0.881744, 0.45027, 0.140659),
            (0.401823, -0.89822, -0.178152), (-0.05402, 0.791344, 0.60898),
            (-0.293774, 0.763994, 0.574465), (-0.450798, 0.610347, 0.651351),
            (-0.638221, 0.186694, 0.746873), (-0.87287, -0.257127, 0.414708),
            (-0.587257, -0.52171, 0.618828), (-0.353658, -0.641974, 0.680291),
            (0.041649, -0.611273, 0.790323), (0.348342, -0.779183, 0.521087),
            (0.499167, -0.622441, 0.602826), (0.790019, -0.303831, 0.5325),
            (0.660118, 0.060733, 0.748702), (0.604921, 0.294161, 0.73996),
            (0.385697, 0.379346, 0.841032), (0.239693, 0.207876, 0.948332),
            (0.012623, 0.258532, 0.96592), (-0.100557, 0.457147, 0.883688),
            (0.046967, 0.628588, 0.776319), (-0.430391, -0.445405, 0.785097),
            (-0.434291, -0.196228, 0.879139), (-0.256637, -0.336867, 0.905902),
            (-0.131372, -0.15891, 0.978514), (0.102379, -0.208767, 0.972592),
            (0.195687, -0.450129, 0.871258), (0.627319, -0.423148, 0.653771),
            (0.687439, -0.171583, 0.705682), (0.27592, -0.021255, 0.960946),
            (0.459367, 0.157466, 0.874178), (0.285395, 0.583184, 0.760556),
            (-0.812174, 0.460303, 0.358461), (-0.189068, 0.641223, 0.743698),
            (-0.338875, 0.47648, 0.811252), (-0.920994, 0.347186, 0.176727),
            (0.040639, 0.024465, 0.998874), (-0.739132, -0.353747, 0.57319),
            (-0.603512, -0.286615, 0.74406), (-0.188676, -0.547059, 0.815554),
            (-0.026045, -0.39782, 0.917094), (0.267897, -0.649041, 0.712023),
            (0.518246, -0.284891, 0.806386), (0.493451, -0.066533, 0.867225),
            (-0.328188, 0.140251, 0.934143), (-0.328188, 0.140251, 0.934143),
            (-0.328188, 0.140251, 0.934143), (-0.328188, 0.140251, 0.934143),
            (-0.328188, 0.140251, 0.934143), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0),
        ]

        # ============================================================
        # 数学工具函数
        # ============================================================
        def _vec3_dot(a, b):
            return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]

        def _vec3_normalize(v):
            l = math.sqrt(v[0]**2 + v[1]**2 + v[2]**2)
            if l < 1e-10:
                return (0.0, 0.0, 0.0)
            return (v[0]/l, v[1]/l, v[2]/l)

        def _mat3x4_transform_point(mat, point):
            """行向量 [x, y, z, 1] * M"""
            x, y, z = point
            rx = x*mat[0][0] + y*mat[1][0] + z*mat[2][0] + mat[3][0]
            ry = x*mat[0][1] + y*mat[1][1] + z*mat[2][1] + mat[3][1]
            rz = x*mat[0][2] + y*mat[1][2] + z*mat[2][2] + mat[3][2]
            return (rx, ry, rz)

        def _mat4x4_transform_vec(mat, vec):
            """方向向量变换 (w=0)"""
            x, y, z = vec
            rx = x*mat[0][0] + y*mat[1][0] + z*mat[2][0]
            ry = x*mat[0][1] + y*mat[1][1] + z*mat[2][1]
            rz = x*mat[0][2] + y*mat[1][2] + z*mat[2][2]
            return (rx, ry, rz)

        def _mat4x4_multiply(a, b):
            """4x4 矩阵乘法（行主序）"""
            result = [[0.0]*4 for _ in range(4)]
            for i in range(4):
                for j in range(4):
                    s = 0.0
                    for k in range(4):
                        s += a[i][k] * b[k][j]
                    result[i][j] = s
            return result

        def _build_identity():
            return [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]

        def _build_translation(tx, ty, tz):
            return [[1,0,0,0],[0,1,0,0],[0,0,1,0],[tx,ty,tz,1]]

        def _build_scale(sx, sy, sz):
            return [[sx,0,0,0],[0,sy,0,0],[0,0,sz,0],[0,0,0,1]]

        def _build_rotation_z(angle_deg):
            rad = math.radians(angle_deg)
            c, s = math.cos(rad), math.sin(rad)
            return [[c,s,0,0],[-s,c,0,0],[0,0,1,0],[0,0,0,1]]

        def _build_base_matrix(hva_matrix, scale_vec, tailer_scale):
            """构建 base 矩阵（来自 gdi.cpp）
            base.m[row][col] = matrix._data[col][row] (前3x3)
            base.m[3][col] = matrix._data[col][3] * scale_vec[col] * tailer.scale
            """
            mat = hva_matrix  # 3x4: mat[row][col]
            sx, sy, sz = scale_vec
            return [
                [mat[0][0], mat[1][0], mat[2][0], 0.0],
                [mat[0][1], mat[1][1], mat[2][1], 0.0],
                [mat[0][2], mat[1][2], mat[2][2], 0.0],
                [mat[0][3]*sx*tailer_scale, mat[1][3]*sy*tailer_scale,
                 mat[2][3]*sz*tailer_scale, 1.0],
            ]

        def _vxl_projection(canvas_w, canvas_h, position):
            """官方等距投影公式（gdi.cpp）"""
            x, y, z = position
            sqrt2 = math.sqrt(2.0)
            sqrt3 = math.sqrt(3.0)
            f = 5000.0
            sx = canvas_w/2.0 + (x - y)/sqrt2
            sy = canvas_h/2.0 + (x + y)/2.0/sqrt2 - z*sqrt3/2.0
            sz = sqrt3/2.0/f * (4000.0*sqrt2/3.0 - (x+y)/sqrt2 - z/sqrt3)
            return (sx, sy, sz)

        def _rgb_to_hsv(r, g, b):
            """与 shaders.hlsl 中的 RGBtoHSV 完全一致"""
            if g < b:
                P = (b, g, -1.0, 2.0/3.0)
            else:
                P = (g, b, 0.0, -1.0/3.0)
            if r < P[0]:
                Q = (P[0], P[1], P[3], r)
            else:
                Q = (r, P[1], P[2], P[0])
            eps = 1e-10
            C = Q[0] - min(Q[3], Q[1])
            H = abs((Q[3] - Q[1]) / (6.0*C + eps) + Q[2])
            S = C / (Q[0] + eps)
            V = Q[0]
            return (H, S, V)

        def _hsv_to_rgb(h, s, v):
            """与 shaders.hlsl 中的 HSVtoRGB 一致"""
            R = abs(h*6.0 - 3.0) - 1.0
            G = 2.0 - abs(h*6.0 - 2.0)
            B = 2.0 - abs(h*6.0 - 4.0)
            R = max(0.0, min(1.0, R))
            G = max(0.0, min(1.0, G))
            B = max(0.0, min(1.0, B))
            return ((R-1)*s+1)*v, ((G-1)*s+1)*v, ((B-1)*s+1)*v

        # ============================================================
        # 加载调色板和 VPL
        # ============================================================
        def _resolve_palette_and_vpl(vxl_res, ext_pal, ext_pal_path, ext_vpl_path, ext_vpl=None):
            """加载 PAL 调色板和 VPL 法线查找表"""
            # ---- 加载 VPL ----
            vpl_data = None
            # 优先使用已解析的 vpl dict
            if ext_vpl is not None and isinstance(ext_vpl, dict):
                vpl_data = ext_vpl
            elif ext_vpl_path is not None:
                try:
                    vpl_data = load_vpl(ext_vpl_path)
                except Exception as e:
                    logging.warning(f'加载 VPL 文件失败: {ext_vpl_path}, {e}')
            if vpl_data is None:
                for _p in ['voxels.vpl',
                           os.path.join(os.path.dirname(__file__), '..', '..', 'voxels.vpl'),
                           os.path.join(os.getcwd(), 'voxels.vpl')]:
                    try:
                        _p = os.path.abspath(_p)
                        if os.path.exists(_p):
                            vpl_data = load_vpl(_p)
                            break
                    except Exception:
                        continue

            # ---- 加载 PAL ----
            palette = None
            if ext_pal is not None:
                if isinstance(ext_pal, (list, tuple)):
                    if len(ext_pal) == 768 and not isinstance(ext_pal[0], (tuple, list)):
                        palette = [(ext_pal[i*3], ext_pal[i*3+1], ext_pal[i*3+2]) for i in range(256)]
                    elif len(ext_pal) == 256 and isinstance(ext_pal[0], (tuple, list)):
                        palette = list(ext_pal)
            if palette is None and ext_pal_path is not None:
                try:
                    pal_flat = load_pal(ext_pal_path)
                    palette = [(pal_flat[i*3], pal_flat[i*3+1], pal_flat[i*3+2]) for i in range(256)]
                except Exception as e:
                    logging.warning(f'加载 PAL 文件失败: {ext_pal_path}, {e}')
            if palette is None:
                for _p in ['unittem.pal',
                           os.path.join(os.path.dirname(__file__), '..', '..', 'unittem.pal'),
                           os.path.join(os.getcwd(), 'unittem.pal')]:
                    try:
                        _p = os.path.abspath(_p)
                        if os.path.exists(_p):
                            pal_flat = load_pal(_p)
                            palette = [(pal_flat[i*3], pal_flat[i*3+1], pal_flat[i*3+2]) for i in range(256)]
                            break
                    except Exception:
                        continue
            if palette is None:
                pal = vxl_res.get('palette', [])
                if pal and not all(r == 0 and g == 0 and b == 0 for r, g, b in pal):
                    palette = list(pal)
            if palette is None:
                palette = [(i, i, i) for i in range(256)]
            return palette, vpl_data

        palette, vpl_data = _resolve_palette_and_vpl(
            vxl_result, external_palette, pal_path, vpl_path, external_vpl)

        # ---- 解析 remap_color ----
        _preset_colors = {
            'red': (252, 0, 0), 'blue': (50, 80, 200), 'green': (30, 180, 50),
            'yellow': (220, 200, 30), 'orange': (220, 130, 20), 'purple': (150, 40, 180),
        }
        _resolved_remap = None
        if remap_color is not None:
            if isinstance(remap_color, str):
                _resolved_remap = _preset_colors.get(remap_color.lower(), (252, 0, 0))
            else:
                _resolved_remap = remap_color

        # ---- 统一 VPL 数据格式 ----
        # basereader 的 load_vpl 返回 normal_table/num_sections
        # standalone 的 load_vpl 返回 sections/section_count
        # 这里统一为 sections/section_count
        vpl_sections = None
        vpl_section_count = 0
        if vpl_data is not None:
            if 'sections' in vpl_data:
                vpl_sections = vpl_data['sections']
                vpl_section_count = vpl_data.get('section_count', len(vpl_sections))
            elif 'normal_table' in vpl_data:
                vpl_sections = vpl_data['normal_table']
                vpl_section_count = vpl_data.get('num_sections', len(vpl_sections))

        # ============================================================
        # 收集所有需要渲染的 (vxl_result, hva_result) 对
        # 每个 VXL 需要关联自己的 HVA，这样每个 limb 才能找到正确的变换矩阵
        # ============================================================
        def _collect_limb_indices(vxl_res, l_index):
            """返回 limb 索引列表"""
            limbs = vxl_res.get('limbs', [])
            if l_index == 'all':
                return list(range(len(limbs)))
            elif isinstance(l_index, int) and l_index < len(limbs):
                return [l_index]
            return []

        # all_render_items: [(limb, section_idx, hva_data), ...]
        # limb: _parse_vxl 返回的 limb 字典
        # section_idx: 该 limb 在 VXL 中的索引（用于查找 HVA 矩阵）
        # hva_data: 对应的 HVA 数据（可以为 None）
        all_render_items = []

        # 主体 VXL
        main_limbs = vxl_result.get('limbs', [])
        for idx in _collect_limb_indices(vxl_result, limb_index):
            all_render_items.append((main_limbs[idx], idx, hva_result))

        # 添加额外的 VXL 部件
        if extra_vxls:
            for item in extra_vxls:
                extra_vxl = None
                extra_hva = None
                extra_li = 'all'
                if isinstance(item, (list, tuple)):
                    # (vxl_result, hva_result) 或 (vxl_result, hva_result, limb_index)
                    if len(item) >= 1:
                        extra_vxl = item[0]
                    if len(item) >= 2:
                        # 第二个元素：如果是 dict 则为 HVA，如果是 int/str 则为 limb_index
                        if isinstance(item[1], dict):
                            extra_hva = item[1]
                        elif isinstance(item[1], (int, str)):
                            extra_li = item[1]
                    if len(item) >= 3 and isinstance(item[2], (int, str)):
                        extra_li = item[2]
                elif isinstance(item, dict):
                    extra_vxl = item
                else:
                    extra_vxl = item
                if extra_vxl is not None:
                    extra_limbs = extra_vxl.get('limbs', [])
                    for idx in _collect_limb_indices(extra_vxl, extra_li):
                        all_render_items.append((extra_limbs[idx], idx, extra_hva))

        if not all_render_items:
            return None

        # ============================================================
        # 设置渲染参数（完全按照 gdi.cpp）
        # ============================================================
        if light_dir is None:
            light_dir = (0.2013022, 0.9101138, -0.3621709)

        camera_dir = (1.0, 1.0, math.sqrt(2.0) / math.sqrt(3.0))
        alpha_d = 3.0

        lx, ly, lz = light_dir
        l2 = _vec3_normalize((lx, ly, lz + 1.0))

        W = canvas_size
        H = canvas_size

        # 世界矩阵 = 旋转矩阵
        world = _build_rotation_z(rotation_deg)

        # 颜色缓冲和深度缓冲
        color_buffer = np.zeros((H, W, 4), dtype=np.uint8)
        zbuffer = np.full((H, W), float('inf'), dtype=np.float64)

        # 用调色板第 0 色填充背景
        bg_r, bg_g, bg_b = palette[0]
        color_buffer[:, :, 0] = bg_r
        color_buffer[:, :, 1] = bg_g
        color_buffer[:, :, 2] = bg_b
        color_buffer[:, :, 3] = 255

        # ============================================================
        # 预计算每个部件的世界空间 Z 范围，检测炮塔是否埋入车身
        # ============================================================
        def _calc_limb_world_z_range(limb, section_idx, limb_hva):
            """计算某个 limb 在世界空间中的 Z 轴范围（不含旋转，只看原始偏移）"""
            x_s = limb['x_size']
            y_s = limb['y_size']
            z_s = limb['z_size']
            if x_s == 0 or y_s == 0 or z_s == 0:
                return (0.0, 0.0)

            if (limb_hva is not None
                    and section_idx < limb_hva.get('section_count', 0)):
                df = frame if frame < limb_hva.get('frame_count', 1) else 0
                hva_mat = limb_hva['matrices'][df][section_idx]
            else:
                tf = limb.get('transform', [1,0,0,0, 0,1,0,0, 0,0,1,0])
                hva_mat = [
                    [tf[0], tf[1], tf[2], tf[3]],
                    [tf[4], tf[5], tf[6], tf[7]],
                    [tf[8], tf[9], tf[10], tf[11]],
                ]

            mn = limb.get('min_bounds', [0, 0, 0])
            mx = limb.get('max_bounds', [x_s, y_s, z_s])
            ls = limb.get('scale', 1.0 / max(x_s, y_s, z_s, 1))

            svx = (mx[0] - mn[0]) / x_s
            svy = (mx[1] - mn[1]) / y_s
            svz = (mx[2] - mn[2]) / z_s

            base_m = _build_base_matrix(hva_mat, (svx, svy, svz), ls)
            trans_m = _build_translation(mn[0], mn[1], mn[2])
            scale_m = _build_scale(svx, svy, svz)
            temp_m = _mat4x4_multiply(trans_m, scale_m)
            pos_m = _mat4x4_multiply(temp_m, base_m)
            # 注意：这里不乘 world（旋转矩阵），因为旋转只绕 Z 轴，不影响 Z 范围

            # 用包围盒的 8 个角点计算世界空间 Z 范围
            z_min_world = float('inf')
            z_max_world = float('-inf')
            for cx in (0, x_s):
                for cy in (0, y_s):
                    for cz in (0, z_s):
                        pt = _mat3x4_transform_point(pos_m, (float(cx), float(cy), float(cz)))
                        z_min_world = min(z_min_world, pt[2])
                        z_max_world = max(z_max_world, pt[2])
            return (z_min_world, z_max_world)

        # 计算所有部件的 Z 范围
        _limb_z_ranges = []
        for limb_item, sec_idx, l_hva in all_render_items:
            if not limb_item.get('voxels', {}):
                _limb_z_ranges.append(None)
            else:
                _limb_z_ranges.append(_calc_limb_world_z_range(limb_item, sec_idx, l_hva))

        # 以第一个有效部件（车身）为基准，检测后续部件是否埋入
        _z_offsets = [0.0] * len(all_render_items)
        body_z_range = None
        for i, zr in enumerate(_limb_z_ranges):
            if zr is not None:
                body_z_range = zr
                break

        if body_z_range is not None:
            body_z_min, body_z_max = body_z_range
            body_z_height = body_z_max - body_z_min
            for i, zr in enumerate(_limb_z_ranges):
                if zr is None or i == 0:
                    continue
                part_z_min, part_z_max = zr
                part_z_height = part_z_max - part_z_min
                if part_z_height <= 0:
                    continue

                # 计算该部件落在车身 Z 范围内的重叠量
                overlap_min = max(body_z_min, part_z_min)
                overlap_max = min(body_z_max, part_z_max)
                overlap = max(0.0, overlap_max - overlap_min)
                overlap_ratio = overlap / part_z_height

                # 如果超过 50% 的高度埋在车身中，则需要抬高
                if overlap_ratio > 0.5:
                    # 将该部件抬高到车身顶部，底部对齐车身顶部偏下一点（嵌入 20% 车身高度，看起来更自然）
                    desired_z_min = body_z_max - body_z_height * 0.2
                    z_shift = desired_z_min - part_z_min
                    if z_shift > 0:
                        _z_offsets[i] = z_shift
                        logging.debug(f"  [炮塔修正] 部件{i}: Z范围({part_z_min:.2f}~{part_z_max:.2f}) "
                                      f"车身Z范围({body_z_min:.2f}~{body_z_max:.2f}) "
                                      f"重叠{overlap_ratio*100:.0f}%, 抬高 {z_shift:.2f}")

        # ============================================================
        # 渲染每个 limb
        # ============================================================
        for _render_idx, (limb, section_idx, limb_hva) in enumerate(all_render_items):
            x_size = limb['x_size']
            y_size = limb['y_size']
            z_size = limb['z_size']
            voxels = limb.get('voxels', {})
            if not voxels:
                continue

            # NormalsMode=2 uses Tiberian Sun's 36-normal encoding.  Those
            # indices are incompatible with the RA2 256-normal table.  Build
            # normals from the voxel shell so legacy models retain VPL lighting
            # without falsely culling visible voxels.
            uses_ts_normals = limb.get('norm_type') == 2
            ts_surface_normals = limb.get('_ts_surface_normals')
            if uses_ts_normals:
                if ts_surface_normals is None:
                    occupied = {
                        (col_x, col_y, vox['z'])
                        for (col_x, col_y), col_voxels in voxels.items()
                        for vox in col_voxels
                    }
                    ts_surface_normals = {}
                    neighbor_directions = (
                        (-1, 0, 0), (1, 0, 0), (0, -1, 0),
                        (0, 1, 0), (0, 0, -1), (0, 0, 1),
                    )
                    for point in occupied:
                        nx = ny = nz = 0.0
                        px, py, pz = point
                        for dx_n, dy_n, dz_n in neighbor_directions:
                            if (px + dx_n, py + dy_n, pz + dz_n) not in occupied:
                                nx += dx_n
                                ny += dy_n
                                nz += dz_n
                        ts_surface_normals[point] = _vec3_normalize((nx, ny, nz))
                    limb['_ts_surface_normals'] = ts_surface_normals

            # ---- 构建 HVA 矩阵 ----
            # 优先使用 HVA 数据（包含正确的位置偏移），否则回退到 VXL tailer 内嵌矩阵
            if (limb_hva is not None
                    and section_idx < limb_hva.get('section_count', 0)):
                drawing_frame = frame if frame < limb_hva.get('frame_count', 1) else 0
                hva_matrix = limb_hva['matrices'][drawing_frame][section_idx]
            else:
                # 回退：使用 VXL tailer 中的内嵌 transform
                transform = limb.get('transform', [1,0,0,0, 0,1,0,0, 0,0,1,0])
                hva_matrix = [
                    [transform[0], transform[1], transform[2], transform[3]],
                    [transform[4], transform[5], transform[6], transform[7]],
                    [transform[8], transform[9], transform[10], transform[11]],
                ]

            min_bounds = limb.get('min_bounds', [0, 0, 0])
            max_bounds = limb.get('max_bounds', [x_size, y_size, z_size])
            limb_scale = limb.get('scale', 1.0 / max(x_size, y_size, z_size, 1))

            # scale_vec = (max_bound - min_bound) / vxl_dimension
            sx = (max_bounds[0] - min_bounds[0]) / x_size if x_size > 0 else 1.0
            sy = (max_bounds[1] - min_bounds[1]) / y_size if y_size > 0 else 1.0
            sz = (max_bounds[2] - min_bounds[2]) / z_size if z_size > 0 else 1.0
            scale_vec = (sx, sy, sz)

            translation_to_center = _build_translation(min_bounds[0], min_bounds[1], min_bounds[2])
            scale_mat = _build_scale(sx, sy, sz)
            base = _build_base_matrix(hva_matrix, scale_vec, limb_scale)

            # position_transform = translation_to_center * scale * base * world
            temp = _mat4x4_multiply(translation_to_center, scale_mat)
            temp = _mat4x4_multiply(temp, base)
            position_transform = _mat4x4_multiply(temp, world)

            # ---- 应用炮塔高度修正偏移 ----
            z_off = _z_offsets[_render_idx]
            if z_off != 0.0:
                # 在世界空间中沿 Z 轴平移：直接修改 position_transform 的平移行
                position_transform[3][2] += z_off

            # normal_transform = base * world
            normal_transform = _mat4x4_multiply(base, world)

            # ---- 预计算 VPL 重索引表 ----
            vpl_reindex_table = [0] * 256
            if vpl_sections is not None:
                for ni in range(256):
                    normal = _GAME_NORMALS[ni]
                    tn = _mat4x4_transform_vec(normal_transform, normal)
                    cos_n_l = _vec3_dot(tn, light_dir)
                    cos_n_l2 = _vec3_dot(tn, l2)
                    f1 = max(0.0, cos_n_l)
                    denom = alpha_d - (alpha_d - 1.0) * cos_n_l2
                    f2_val = cos_n_l2 / denom if abs(denom) > 1e-10 else 0.0
                    f2 = max(0.0, f2_val)
                    vpl_table_idx = int(16.0 * (f1 + f2))
                    vpl_table_idx = min(vpl_section_count - 1, max(0, vpl_table_idx))
                    vpl_reindex_table[ni] = vpl_table_idx

            # ---- 预计算基向量 ----
            dx = _mat4x4_transform_vec(position_transform, (1.0, 0.0, 0.0))
            dy = _mat4x4_transform_vec(position_transform, (0.0, 1.0, 0.0))
            dz = _mat4x4_transform_vec(position_transform, (0.0, 0.0, 1.0))
            base_pt = _mat3x4_transform_point(position_transform, (0.0, 0.0, 0.0))

            # ---- 遍历体素 ----
            # _parse_vxl 格式: voxels = {(x,y): [{'z':..., 'color':..., 'normal':...}, ...]}
            for (col_x, col_y), col_voxels in voxels.items():
                for vox in col_voxels:
                    vz = vox['z']
                    color_idx = vox['color']
                    normal_idx = vox['normal']

                    if color_idx == 0:
                        continue

                    # 获取法线
                    if uses_ts_normals:
                        normal = ts_surface_normals.get((col_x, col_y, vz), (0.0, 0.0, 1.0))
                    else:
                        normal = _GAME_NORMALS[normal_idx] if normal_idx < len(_GAME_NORMALS) else (0, 0, 1)

                    # 变换法线
                    tn = _mat4x4_transform_vec(normal_transform, normal)

                    # 背面剔除
                    if not uses_ts_normals and _vec3_dot(tn, camera_dir) < 0.0:
                        continue

                    # 计算世界坐标
                    mx = base_pt[0] + col_x*dx[0] + col_y*dy[0] + vz*dz[0]
                    my = base_pt[1] + col_x*dx[1] + col_y*dy[1] + vz*dz[1]
                    mz = base_pt[2] + col_x*dx[2] + col_y*dy[2] + vz*dz[2]

                    # 投影
                    scr_x, scr_y, scr_z = _vxl_projection(W, H, (mx, my, mz))
                    buf_x = int(scr_x)
                    buf_y = int(scr_y)

                    if buf_x < 0 or buf_x >= W or buf_y < 0 or buf_y >= H:
                        continue

                    # 深度测试
                    if scr_z >= zbuffer[buf_y][buf_x]:
                        continue

                    # VPL 查表光照
                    if vpl_sections is not None:
                        if uses_ts_normals:
                            cos_n_l = _vec3_dot(tn, light_dir)
                            cos_n_l2 = _vec3_dot(tn, l2)
                            f1 = max(0.0, cos_n_l)
                            denom = alpha_d - (alpha_d - 1.0) * cos_n_l2
                            f2_val = cos_n_l2 / denom if abs(denom) > 1e-10 else 0.0
                            f2 = max(0.0, f2_val)
                            vpl_table_idx = int(16.0 * (f1 + f2))
                            vpl_table_idx = min(vpl_section_count - 1, max(0, vpl_table_idx))
                        else:
                            vpl_table_idx = vpl_reindex_table[normal_idx]
                        real_color_idx = vpl_sections[vpl_table_idx][color_idx]

                        # 阵营色处理（官方 shaders.hlsl pmain）
                        if _resolved_remap is not None and 16 <= real_color_idx < 32:
                            i_remap = real_color_idx - 16
                            pi = math.pi
                            h, s, v = _rgb_to_hsv(
                                _resolved_remap[0]/255.0,
                                _resolved_remap[1]/255.0,
                                _resolved_remap[2]/255.0)
                            s2 = s * math.sin(i_remap * pi/67.5 + pi/3.6)
                            v2 = v * math.cos(i_remap * 7.0*pi/270.0 + pi/9.0)
                            fr, fg, fb = _hsv_to_rgb(h,
                                                     max(0.0, min(1.0, s2)),
                                                     max(0.0, min(1.0, v2)))
                            final_r = max(0, min(255, int(fr * 255)))
                            final_g = max(0, min(255, int(fg * 255)))
                            final_b = max(0, min(255, int(fb * 255)))
                        else:
                            final_r, final_g, final_b = palette[real_color_idx]
                    else:
                        # 无 VPL 时直接使用调色板颜色
                        final_r, final_g, final_b = palette[color_idx]

                    color_buffer[buf_y][buf_x] = [final_r, final_g, final_b, 255]
                    zbuffer[buf_y][buf_x] = scr_z

        # ============================================================
        # 裁剪透明区域并返回 PIL Image
        # ============================================================
        bg_color_arr = np.array([bg_r, bg_g, bg_b, 255], dtype=np.uint8)
        mask = np.any(color_buffer != bg_color_arr, axis=2)

        if not np.any(mask):
            return None

        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]

        pad = 4
        rmin = max(0, rmin - pad)
        rmax = min(H - 1, rmax + pad)
        cmin = max(0, cmin - pad)
        cmax = min(W - 1, cmax + pad)

        cropped = color_buffer[rmin:rmax+1, cmin:cmax+1].copy()
        bg_mask = np.all(cropped[:, :, :3] == [bg_r, bg_g, bg_b], axis=2)
        cropped[bg_mask, 3] = 0

        return Image.fromarray(cropped, 'RGBA')

    def decode40(self, src: bytes, dst: bytearray):
        s = 0
        d = 0
        size = len(dst)

        while s < len(src) and d < size:

            cmd = src[s]
            s += 1

            if cmd == 0:
                if s + 2 > len(src):
                    break

                count = src[s] | (src[s + 1] << 8)
                s += 2

                d += count

            elif cmd < 0x80:
                count = cmd

                dst[d:d + count] = src[s:s + count]

                s += count
                d += count

            elif cmd < 0xC0:
                count = cmd & 0x3F

                value = src[s]
                s += 1

                dst[d:d + count] = bytes([value]) * count
                d += count

            else:
                count = cmd & 0x3F
                d += count


    def decode80(self, src: bytes, dst: bytearray):
        s = 0
        d = 0
        size = len(dst)

        while s < len(src) and d < size:

            cmd = src[s]
            s += 1

            if cmd == 0x80:

                if s + 2 > len(src):
                    break

                count = src[s] | (src[s + 1] << 8)
                s += 2

                dst[d:d + count] = src[s:s + count]

                s += count
                d += count

            elif cmd < 0x80:

                count = cmd

                dst[d:d + count] = src[s:s + count]

                s += count
                d += count

            else:

                count = cmd & 0x7F
                d += count



def load_pal(path):
    """加载 PAL 调色板文件，返回长度 768 的扁平列表 [r,g,b,r,g,b,...]。
    
    PAL 文件格式：256 色 RGB，每色 3 字节，6-bit 深度（只使用低 6 位）。
    根据 ra2ff.txt 文档：转换为 8-bit 时应左移 2 位（<< 2）。
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) != 768:
        raise ValueError("Invalid palette")

    pal = []

    for v in data:
        pal.append((v & 63) << 2)

    return pal


def load_vpl_from_bytes(data):
    """从字节数据解析 VPL 文件（与 load_vpl 逻辑相同，但接受 bytes 而非路径）"""
    import struct
    if len(data) < 784:
        raise ValueError(f'Invalid VPL data: expected at least 784 bytes, got {len(data)}')
    remap_start, remap_end, num_sections, _unknown = struct.unpack_from('<4I', data, 0)
    pal_offset = 16
    palette = []
    for i in range(256):
        r = data[pal_offset + i * 3]
        g = data[pal_offset + i * 3 + 1]
        b = data[pal_offset + i * 3 + 2]
        palette.append((r, g, b))
    normal_table = []
    table_offset = pal_offset + 768
    for s in range(num_sections):
        section = []
        for c in range(256):
            idx = table_offset + s * 256 + c
            section.append(data[idx] if idx < len(data) else c)
        normal_table.append(section)
    return {
        'palette': palette,
        'normal_table': normal_table,
        'num_sections': num_sections,
        'remap_start': remap_start,
        'remap_end': remap_end,
    }


def load_vpl(path):
    """加载 VPL (Voxel Palette Light) 文件，返回调色板和法线查找表。
    
    VPL 文件格式（总计 8976 字节）：
    - 头部 16 字节：
        - uint32 remap_start (通常 16)
        - uint32 remap_end   (通常 31)
        - uint32 num_sections (通常 32，法线查找表的 section 数量)
        - uint32 unknown     (填充/保留字段)
    - 调色板 768 字节：256 色 RGB（每色 3 字节，8-bit 直接值 0-255）
      注意：与 .pal 文件不同，VPL 的调色板是 8-bit 格式，无需转换
    - 法线查找表 8192 字节：32 sections × 256 bytes
      normal_table[section][color_index] → new_color_index
      用于根据光照方向调整体素颜色（模拟光照明暗）
    
    RA2 VXL 渲染的正确流程：
    1. 用 VPL 调色板（8-bit）作为基础调色板：color_index → RGB
    2. VPL 的法线查找表用于光照：根据体素的 normal_index 和光照方向，
       选择 section，将 color_index 映射到同色系但不同亮度的 new_color_index
    3. 最终用调色板查找 new_color_index 得到光照后的 RGB
    
    返回:
      dict: {
          'palette': [(r,g,b), ...],  # 256 色，8-bit (0-255)
          'normal_table': [[int*256]*32],  # 32 个 section，每个 256 字节的查找表
          'num_sections': int,  # section 数量（通常为 32）
          'remap_start': int,   # 阵营色起始索引
          'remap_end': int,     # 阵营色结束索引
      }
    """
    import struct

    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 784:  # 16 头部 + 768 调色板
        raise ValueError(f"Invalid VPL file: expected at least 784 bytes, got {len(data)}")

    # 解析 16 字节头部
    remap_start, remap_end, num_sections, _unknown = struct.unpack_from('<4I', data, 0)

    # 调色板从偏移 16 开始，8-bit RGB 直接值（不需要 6-bit 转换）
    pal_offset = 16
    palette = []
    for i in range(256):
        r = data[pal_offset + i * 3]
        g = data[pal_offset + i * 3 + 1]
        b = data[pal_offset + i * 3 + 2]
        palette.append((r, g, b))

    # 法线查找表从偏移 784 开始（16 + 768 = 784）
    normal_table = []
    table_offset = pal_offset + 768  # 784
    for s in range(num_sections):
        section = []
        for c in range(256):
            idx = table_offset + s * 256 + c
            if idx < len(data):
                section.append(data[idx])
            else:
                section.append(c)  # 兜底：不变
        normal_table.append(section)

    return {
        'palette': palette,
        'normal_table': normal_table,
        'num_sections': num_sections,
        'remap_start': remap_start,
        'remap_end': remap_end,
    }


def read_multilevel_pointer(pm, start_address, depth=1):
    """
    pm: Pymem 实例
    start_address: 初始地址 (可以是基址+偏移后的地址)
    depth: 追踪深度。
           depth=0: 直接读 start_address 的值
           depth=1: 读 start_address 指向的地址里的值 (你当前的需求)
           depth=2: 读 A 指向 B, B 指向 C 的值
    """
    current_addr = start_address
    
    try:
        for i in range(depth + 1):
            # 最后一次循环时，我们读出的是最终数值，而不是下一个地址
            if i == depth:
                return pm.read_int(current_addr)
            
            # 否则，把读到的值当作下一个地址
            current_addr = pm.read_int(current_addr)
            
            # 安全检查：如果读到地址为 0，说明指针断了
            if current_addr == 0:
                return None
    except Exception as e:
        return None


def get_unit_number(name, offset, index, edi_address, pm):
    
    offset = int(offset, 16)
    index = int(index)
    esi_address = edi_address + offset
    weizhi_address = esi_address + 0x4
    val = read_multilevel_pointer(pm, weizhi_address, depth=0)
    finalval = read_multilevel_pointer(pm, val + index, depth=0)
    if finalval is None or finalval == 0:
        return finalval
    print(f"{name} 数值: {finalval}")
    return finalval


if __name__ == '__main__':
    import math
    import sys

    # ============================================================
    # 测试 C 库高性能渲染 (preload + render_vxl_fast)
    # ============================================================

    # 从 MIX 文件中提取 VXL/HVA 文件到当前目录
    mix_files = ["expandmd95.mix", "ra2md.mix", "ra2.mix"]
    name = 'ukmtnk'
    # 必须文件：车身 + 炮塔
    needed_files = [
        f'{name}.vxl', f'{name}.hva',
        f'{name}tur.vxl', f'{name}tur.hva',
    ]
    # 可选文件：炮管（有些素材没有 barl）
    optional_files = [
        f'{name}barl.vxl', f'{name}barl.hva',
    ]

    print(f"=== 从 MIX 文件中提取 {name} 的 VXL/HVA 文件 ===")
    for mf in mix_files:
        if not os.path.exists(mf):
            continue
        mix = MixReader(open(mf, "rb").read())
        for fn in needed_files + optional_files:
            if not os.path.exists(fn):
                try:
                    mix.findini_write(fn)
                    if os.path.exists(fn):
                        print(f"  从 {mf} 提取: {fn}")
                except Exception:
                    pass

    # 检查必须文件是否存在（barl 为可选）
    pal_file = "RA2unittem.pal"
    vpl_file = "voxels.vpl"
    all_required = needed_files + [pal_file, vpl_file]
    missing = [f for f in all_required if not os.path.exists(f)]
    if missing:
        print(f"错误: 以下必须文件不存在: {missing}")
        print("请确保 RA2unittem.pal 和 voxels.vpl 在当前目录")
        sys.exit(1)
    # 检查可选文件
    has_barl = all(os.path.exists(f) for f in optional_files)
    if not has_barl:
        print(f"  注意: 未找到 barl 文件，将跳过炮管渲染")

    # ============================================================
    # 方式1: C 库高性能渲染 (推荐)
    # ============================================================
    print(f"\n=== 方式1: C 库高性能渲染 ({name}) ===")
    t0 = time.time()
    # 如果没有 barl，传空字符串（C库会自动跳过）
    barl_vxl = f'{name}barl.vxl' if has_barl else ''
    barl_hva = f'{name}barl.hva' if has_barl else ''
    ok = MixReader.preload_vxl_files(
        f'{name}.vxl', f'{name}.hva',
        f'{name}tur.vxl', f'{name}tur.hva',
        barl_vxl, barl_hva,
        pal_file, vpl_file,
    )
    t_load = time.time()
    if ok:
        print(f"  预加载耗时: {(t_load-t0)*1000:.1f}ms")
        angles = [0, 45, 90, 135, 180, 225, 270, 315]
        for angle in angles:
            t_r0 = time.time()
            img = MixReader.render_vxl_fast(rotation_deg=angle)
            t_r1 = time.time()
            if img:
                img.save(f"fast_{name}_{angle:03d}deg.png")
                print(f"  角度 {angle:3d}°: {(t_r1-t_r0)*1000:.2f}ms, 尺寸 {img.size}")
            else:
                print(f"  角度 {angle:3d}°: 渲染失败")
        t1 = time.time()
        print(f"  总计: {(t1-t0)*1000:.1f}ms (含预加载)")
    else:
        print("  C 库加载失败，跳过")

    # ============================================================
    # 方式2: Python 纯软件渲染 (兼容模式，用于对比)
    # ============================================================
    print(f"\n=== 方式2: Python 纯软件渲染 ({name}, 用于对比) ===")

    # 从 MIX 中加载 VXL/HVA 数据
    vxl = None
    vxl_tur = None
    vxl_barl = None
    hva_body = None
    hva_turret = None
    hva_barl = None

    for mf in mix_files:
        if not os.path.exists(mf):
            continue
        mix = MixReader(open(mf, "rb").read())
        if vxl is None:
            vxl = mix.findvxl(f"{name}.vxl")
            if vxl:
                print(f"  从 {mf} 找到 {name}.vxl")
        if vxl_tur is None:
            vxl_tur = mix.findvxl(f'{name}tur.vxl')
            if vxl_tur:
                print(f"  从 {mf} 找到 {name}tur.vxl")
        if vxl_barl is None:
            vxl_barl = mix.findvxl(f'{name}barl.vxl')
            if vxl_barl:
                print(f"  从 {mf} 找到 {name}barl.vxl")
        if hva_body is None:
            hva_body = mix.findhva(f'{name}.hva')
            if hva_body:
                print(f"  从 {mf} 找到 {name}.hva")
        if hva_turret is None:
            hva_turret = mix.findhva(f'{name}tur.hva')
            if hva_turret:
                print(f"  从 {mf} 找到 {name}tur.hva")
        if hva_barl is None:
            hva_barl = mix.findhva(f'{name}barl.hva')
            if hva_barl:
                print(f"  从 {mf} 找到 {name}barl.hva")
        # 只要求车身和炮塔必须存在，barl 为可选
        if all([vxl, vxl_tur, hva_body, hva_turret]):
            # 如果 barl 也都找到了，或者已经遍历完所有 mix，就停止
            if all([vxl_barl, hva_barl]):
                break

    # ============================================================
    # 诊断信息：打印各部件的缩放参数
    # ============================================================
    print(f"\n=== VXL 部件缩放诊断信息 ({name}) ===")
    diag_parts = [
        (f"{name}.vxl (车身)", vxl, hva_body),
        (f"{name}tur.vxl (炮塔)", vxl_tur, hva_turret),
        (f"{name}barl.vxl (炮管)", vxl_barl, hva_barl),
    ]
    for part_name, part_vxl, part_hva in diag_parts:
        if part_vxl is None:
            print(f"\n  [{part_name}] 未找到")
            continue
        limbs = part_vxl.get('limbs', [])
        print(f"\n  [{part_name}] limb 数量: {len(limbs)}")
        for li, limb in enumerate(limbs):
            x_size = limb['x_size']
            y_size = limb['y_size']
            z_size = limb['z_size']
            scale = limb.get('scale', 0)
            min_b = limb.get('min_bounds', [0,0,0])
            max_b = limb.get('max_bounds', [0,0,0])
            # scale_vec
            sx = (max_b[0] - min_b[0]) / x_size if x_size > 0 else 0
            sy = (max_b[1] - min_b[1]) / y_size if y_size > 0 else 0
            sz = (max_b[2] - min_b[2]) / z_size if z_size > 0 else 0
            print(f"    limb[{li}] '{limb.get('name', '?')}':")
            print(f"      dimension: ({x_size}, {y_size}, {z_size})")
            print(f"      tailer.scale: {scale}")
            print(f"      min_bounds: ({min_b[0]:.4f}, {min_b[1]:.4f}, {min_b[2]:.4f})")
            print(f"      max_bounds: ({max_b[0]:.4f}, {max_b[1]:.4f}, {max_b[2]:.4f})")
            print(f"      scale_vec: ({sx:.6f}, {sy:.6f}, {sz:.6f})")
            print(f"      world_size: ({max_b[0]-min_b[0]:.4f}, {max_b[1]-min_b[1]:.4f}, {max_b[2]-min_b[2]:.4f})")
            # VXL tailer 内嵌 transform
            transform = limb.get('transform', [1,0,0,0, 0,1,0,0, 0,0,1,0])
            print(f"      tailer.transform 平移: ({transform[3]:.4f}, {transform[7]:.4f}, {transform[11]:.4f})")
            # HVA 矩阵 (frame 0)
            if part_hva is not None and li < part_hva.get('section_count', 0):
                hva_mat = part_hva['matrices'][0][li]
                print(f"      HVA[frame0] 平移: ({hva_mat[0][3]:.4f}, {hva_mat[1][3]:.4f}, {hva_mat[2][3]:.4f})")
                # 计算实际世界空间偏移
                wx = hva_mat[0][3] * sx * scale
                wy = hva_mat[1][3] * sy * scale
                wz = hva_mat[2][3] * sz * scale
                print(f"      HVA 世界偏移 (平移*scale_vec*tailer_scale): ({wx:.4f}, {wy:.4f}, {wz:.4f})")
            else:
                print(f"      HVA: 无数据")

    # 构建 extra_vxls 列表
    extra_vxl_list = []
    if vxl_tur is not None:
        extra_vxl_list.append((vxl_tur, hva_turret))
    if vxl_barl is not None:
        extra_vxl_list.append((vxl_barl, hva_barl))
    print(f"\n  将渲染 {1 + len(extra_vxl_list)} 个 VXL 部件")

    angles = [0, 45, 90, 135, 180, 225, 270, 315]
    for angle in angles:
        t = time.time()
        img = MixReader.render_vxl(vxl, limb_index='all',
                                   canvas_size=256,
                                   pal_path=pal_file, vpl_path=vpl_file,
                                   remap_color=None,
                                   rotation_deg=angle,
                                   hva_result=hva_body,
                                   extra_vxls=extra_vxl_list if extra_vxl_list else None)
        elapsed = time.time() - t
        if img:
            img.save(f"python_{name}_{angle:03d}deg.png")
            print(f"  角度 {angle:3d}°: {elapsed:.2f}s, 尺寸 {img.size}")
        else:
            print(f"  角度 {angle:3d}°: 渲染失败")
