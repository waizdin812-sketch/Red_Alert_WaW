from pathlib import Path
p=Path('launcher_lib/core/patch/PATCHES.md');s=p.read_text(encoding='utf-8');a=s.index('### 分离反隐和反潜');b=s.index('### 运输单位自动装载步兵',a);section='''### 分离反隐和反潜

保留原有 Sensors 和 SensorsSight，用两个可选开关分别关闭反潜或反隐。Sensors=yes 开启探测器；不写新增开关时默认同时反潜、反隐，两者共用 SensorsSight 探测距离。

```ini
[BOTH]
Sensors=yes
SensorsSight=6

[ANTI_CLOAK]
Sensors=yes
SensorsSight=6
SensorsAntiSub=no

[ANTI_SUB]
Sensors=yes
SensorsSight=8
SensorsAnticloak=no
```

- Sensors：探测器总开关；设为 no 时两个通道均不启用。
- SensorsSight：共享探测半径，单位为格；反隐沿用原生距离行为，反潜有效半径为 1 至 255。
- SensorsAntiSub：是否反潜，默认 yes；设为 no 关闭对 Underwater=yes 目标的探测。
- SensorsAnticloak：是否反隐，默认 yes；设为 no 关闭对非水下隐形目标的探测。
- 两个可选开关都为 no 时不提供这两种探测能力；不需要额外的 Sonar 或 SonarSight。

反潜按目标类型 Underwater=yes 区分，不按颜色或当前高度区分。死亡、离图及运输中的单位不提供反潜。反潜覆盖由同阵营有效探测单位共享，严格圆周边界不计入；邻近强制显形只使用邻近探测单位自己的开关与距离。

正常浮出、开火显形、所属关系及原生可见性例外继续生效，攻击水下目标仍需配置相应武器能力。修改规则后重新开局，联机各方使用一致功能版本及规则。

''';p.write_text(s[:a]+section+s[b:],encoding='utf-8')
