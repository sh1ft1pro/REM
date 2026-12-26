# Техническая документация к роботу «ZOV»

## 1. Правильное расположение

Во время работы и настройки робот должен располагаться **передней панелью** (ориентируйтесь по возвышению на корпусе).

**Ориентиры передней панели:**
* Возвышение на корпусе.
* Маркировка `ZOV`.
* Основные клеммные колодки.
* Экстренная кнопка (STOP).

---

## 2. Подключение электрических компонентов (распиновка)

### Расположение моторов и узлов
Ниже приведена схема расположения колёс/моторов относительно передней панели (вид сверху):

```mermaid
flowchart TB
    Front["🔼 ПЕРЕДНЯЯ ПАНЕЛЬ<br/>Возвышение • ZOV • Клеммы • Экстренная кнопка 🛑"]

    subgraph Platform ["ПЛАТФОРМА РОБОТА (вид сверху)"]
        direction TB
        subgraph FrontAxle ["Передняя часть"]
            direction LR
            M1(("⚙️ Мотор 1<br/>D2 / D3")) ~~~ M2(("⚙️ Мотор 2<br/>D4 / D5"))
        end
        subgraph BackAxle ["Задняя часть"]
            direction LR
            M3(("⚙️ Мотор 3<br/>D6 / D7")) ~~~ M4(("⚙️ Мотор 4<br/>D8 / D9"))
        end
        FrontAxle ~~~ BackAxle
    end

    Front --- Platform

    style Front fill:#1f6feb,stroke:#58a6ff,color:#fff
    style Platform fill:#161b22,stroke:#30363d,color:#c9d1d9
    style FrontAxle fill:none,stroke:none
    style BackAxle fill:none,stroke:none
    style M1 fill:#238636,stroke:#3fb950,color:#fff
    style M2 fill:#238636,stroke:#3fb950,color:#fff
    style M3 fill:#238636,stroke:#3fb950,color:#fff
    style M4 fill:#238636,stroke:#3fb950,color:#fff
```

### Таблица подключения моторов к контроллеру

| Номер мотора | Контакт IN1 | Контакт IN2 |
| :--- | :---: | :---: |
| **Мотор 1** | `D2` | `D3` |
| **Мотор 2** | `D4` | `D5` |
| **Мотор 3** | `D6` | `D7` |
| **Мотор 4** | `D8` | `D9` |
| **Драйвер сверху (ненужный)** | `D10` | `D11` |
