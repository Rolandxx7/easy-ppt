# 从原句到关系图

用同一条原稿绑定渠道、登记与管理节点；原文作为对照，不用多段文字复述每条关系。

## 项目绑定

```easy-ppt-deck
{
  "version": 3,
  "outline": "outline.md"
}
```

## 全局视觉参数

```easy-ppt-style
{
  "language": "editorial",
  "density": "comfortable"
}
```

## P1

```easy-ppt-page
{
  "id": "P1",
  "diagram": {
    "nodes": [
      {
        "id": "channel-a",
        "ref": 1,
        "label": "渠道 A"
      },
      {
        "id": "channel-b",
        "ref": 1,
        "label": "渠道 B"
      },
      {
        "id": "channel-c",
        "ref": 1,
        "label": "渠道 C"
      },
      {
        "id": "register",
        "ref": 1,
        "label": "统一登记"
      },
      {
        "id": "owner",
        "ref": 1,
        "label": "负责人"
      },
      {
        "id": "progress",
        "ref": 1,
        "label": "进度跟踪"
      }
    ],
    "edges": [
      {
        "from": "channel-a",
        "to": "register"
      },
      {
        "from": "channel-b",
        "to": "register"
      },
      {
        "from": "channel-c",
        "to": "register"
      },
      {
        "from": "register",
        "to": "owner"
      },
      {
        "from": "register",
        "to": "progress"
      }
    ],
    "caption": {
      "ref": 1,
      "label": "原文",
      "detail": "来自多个渠道的需求统一登记，明确负责人，并持续跟踪进度。"
    }
  },
  "design": {
    "message": "多个渠道汇聚登记，并关联负责人和进度",
    "layout": "layered-down",
    "focus": 4,
    "visual": {
      "kind": "diagram",
      "refs": [
        1
      ]
    }
  }
}
```
