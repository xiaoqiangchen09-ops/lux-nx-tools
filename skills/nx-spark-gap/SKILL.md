---
name: nx-spark-gap
description: Siemens NX EDM electrode spark-gap scaling. Use when scaling electrode forming parts for square/circle/sphere orbit modes, diagnosing restore failures, or checking spark gaps.
---

# NX 电极火花位缩放

## 核心规则
- 火花位单值，摇摆量=火花位，不叠加；输入为负数（精 -0.05，粗 -0.10 单边）
- 只缩放成型部分，基准台与字码绝不缩放
- Z 判定：所选面法向即 Z（无符号轴），临时 WCS 运行后恢复；方形/圆形 Z 面不缩，球形全方向偏置
- 四模式操作者自选，无自动跨模式回退：方形缩放/方形分割平移/圆形摇摆/球形摇摆

## 圆形摇摆
1. 删顶/底/台阶 R/C → 侧面一次统一偏置 → 原尺寸恢复；三阶段去参数
2. Z 平面 R/C 一律删除恢复原形状；竖直轴侧边圆角随墙偏置
3. 斜面偏置按水平分量缩放：圆锥 gap×cos(半角)，斜平面 gap×水平分量，水平缩量=设定值
4. 相切链只用于封闭型腔闭环；按齿分圈倒角，弧边仅当圆角半径<倒角腿时排除

## 方形缩放
- 侧/顶 C/R 保原尺寸，其余面 d=gap×(|nx|+|ny|)；先恢复侧边、最后恢复顶部

## 倒角
- 先判断是否倒角（含过渡面），用 NX 倒角命令
- 失败阶梯：成组→逐边→FacesAndTrim→容差0.02→TwoOffsets 等腿

## 验证
- 日志成功不等于几何正确：对比原图面数/体积，测水平间隙不只看法向距离
- 真正倒不上的特征报 NX 原始错误，不用替代面冒充成功
- 写 NXOpen 代码前查官方参考：工厂归属、参数类型、默认值、坐标系
