# 嵌套区域示例

主图占六成，侧栏按实际内容高度组织示例和条件。交换区域树即可改变排列，组件内容独立。

## 项目绑定

```easy-ppt-deck
{
  "version": 3,
  "outline": "outline.md",
  "style_selection": {
    "status": "pending"
  }
}
```

## 全局视觉参数

```easy-ppt-style
{
  "language": "editorial",
  "density": "comfortable",
  "roles": {
    "cover": {
      "background": "142033",
      "ink": "FFFFFF",
      "muted": "D9DFEA",
      "accent": "92D7FF",
      "panel": "26374D",
      "rule": "587084",
      "title_px": 64,
      "footer": false
    },
    "ending": {
      "title_px": 60,
      "footer": false
    }
  }
}
```

## P1

```easy-ppt-page
{
  "id": "P1",
  "compose": {
    "components": {
      "main": {
        "kind": "diagram",
        "layout": "layered-down",
        "focus": 3,
        "content": {
          "nodes": [
            {
              "id": "a",
              "ref": 1,
              "label": "渠道甲"
            },
            {
              "id": "b",
              "ref": 1,
              "label": "渠道乙"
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
              "id": "status",
              "ref": 1,
              "label": "进度跟踪"
            }
          ],
          "edges": [
            {
              "from": "a",
              "to": "register"
            },
            {
              "from": "b",
              "to": "register"
            },
            {
              "from": "register",
              "to": "owner"
            },
            {
              "from": "register",
              "to": "status"
            }
          ]
        }
      },
      "example": {
        "kind": "text",
        "content": {
          "ref": 2,
          "label": "实际示例",
          "detail": "收到一项需求后，登记来源、负责人和当前进度。"
        }
      },
      "notes": {
        "kind": "text",
        "content": {
          "ref": 3,
          "label": "处理条件",
          "detail": "仅处理已经确认的需求，必要说明保留在相邻区域。"
        }
      }
    },
    "regions": {
      "type": "row",
      "weights": [
        6,
        4
      ],
      "gap": 40,
      "children": [
        {
          "type": "component",
          "component": "main"
        },
        {
          "type": "column",
          "sizing": "content",
          "gap": 36,
          "align": "center",
          "children": [
            {
              "type": "component",
              "component": "example"
            },
            {
              "type": "component",
              "component": "notes"
            }
          ]
        }
      ]
    }
  },
  "design": {
    "message": "主图保留汇聚与分支，右侧组织示例和条件",
    "layout": "regions",
    "visual": {
      "kind": "composite",
      "refs": [
        1,
        2,
        3
      ]
    }
  }
}
```
