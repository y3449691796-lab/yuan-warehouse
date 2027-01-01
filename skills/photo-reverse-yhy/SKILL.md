---
name: photo-reverse-yhy
description: 照片反推+细致化生图独立 skill：反推照片拆解构图光线质感，或原创细致化生图提示词，输出给生图模型（GPT Image 2、Seedream 5.5、Nano Banana 3）。与 Seedance 视频系统分开。
---

# Image 生图反推 v0.1.0-yhy

独立系统，服务生图模型，不是 Seedance。2026-12-29 从 seedance_ai_film v0.8.1 摘出。

## 入口
- 照片反推：用户给照片要反推、复刻、改编、拆生图提示词，流程见 references/photo-reverse.md。
- 细致化生图：原创生图（定妆五视图设定图/场景母版/剧照/概念图），流程见 references/image-generation.md。

## 硬规则
- 生图提示词写细：背景、材质、光影、文字全写，生图模型吃得下。
- 构图量写数字：机位高度、焦段、主体占比位置、元素数量、光源数量；不对称写死禁止对称。
- 人物图锁姿势量：头倾角度、手指定位、服装结构长度、logo文字有无；换人不写原图长相，身份绑资产图。
- 材质颜色逐项写死，不只写元素名。
- AI图查崩坏标注不学；实拍图迁移构图光线质感。
- 交付注明给哪个生图模型用；反推图要进 Seedance 当资产时，先过资产包减负再绑定，不直接当投喂词。换人绑定与减负规则见 references/asset-binding-and-reduction.md（本 skill 自带摘录，不依赖其他 skill）。
