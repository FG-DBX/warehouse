# Система складского учёта / 仓储管理系统

Учебный проект на Django: учёт товаров, складов, прихода и расхода, автоматический
пересчёт остатков и оповещения о низком запасе.

基于 Django 的仓储管理系统：管理商品与仓库，办理入库和出库，自动更新库存并支持低库存提醒。

- **Студент / 学生:** Дун Бансинь
- **Стек / 技术栈:** Python 3.13, Django 6.1.1, SQLite
- **Репозиторий / 仓库:** https://github.com/FG-DBX/warehouse

---

## 1. О проекте / 项目简介

**Русский**

Система предназначена для малых и средних складов и заменяет ручной учёт. Товары и
склады хранятся в справочниках, каждая операция прихода или расхода фиксируется с
оператором и датой, а остаток пересчитывается автоматически в одной транзакции с
записью операции. При нехватке запаса расход блокируется. Доступ разделён по ролям:
администратор и кладовщик.

**中文**

本系统面向中小仓库，用于替代手工记账。商品和仓库保存在基础资料中；每次入库或出库
都会记录操作员和日期，系统在同一事务内自动更新库存；出库时如果库存不足会阻止操作。
系统按角色划分权限：管理员和库管员。

---

## 2. Возможности / 功能

**Русский**

- **Товары:** название, артикул (SKU, уникальный), цена, категория, единица измерения.
- **Склады:** название, адрес, ответственное лицо, телефон.
- **Приход (IN):** товар, склад, количество, поставщик — остаток увеличивается.
- **Расход (OUT):** товар, склад, количество, получатель — проверка достаточности
  запаса, остаток уменьшается.
- **Остатки:** просмотр по складам, фильтр по складу, отметка «Низкий запас»
  (меньше 10 единиц).
- **Журналы:** история приходов и расходов, сводка поставщиков.
- **Пользователи:** вход и выход, роли администратор / кладовщик, управление
  пользователями.
- **Интерфейс:** русский язык с китайскими подписями.

**中文**

- **商品管理：** 名称、商品编码（SKU，唯一）、价格、分类、计量单位。
- **仓库管理：** 名称、地址、负责人、联系电话。
- **入库（IN）：** 选择商品、仓库并填写数量、供应商，提交后库存增加。
- **出库（OUT）：** 填写领用人；提交前校验库存是否充足，充足则扣减库存。
- **库存查询：** 按仓库筛选，库存少于 10 个单位时显示「低库存」标记。
- **流水与供应商：** 查看入库/出库记录，供应商按入库记录汇总。
- **用户与权限：** 登录、退出，管理员与库管员两种角色，管理员可管理用户。
- **界面：** 以俄语为主，辅以中文说明。

---

## 3. Роли и права / 角色与权限

| Действие / 功能 | Администратор / 管理员 | Кладовщик / 库管员 |
|---|---|---|
| Главная страница / 首页 | ✅ | ✅（без журнала и оповещений / 无流水与提醒） |
| Товары, категории, склады / 商品、分类、仓库 | ✅ | ✅ |
| Остатки / 库存 | ✅ | ✅（без меток низкого запаса / 无低库存标记） |
| Регистрация прихода и расхода / 办理出入库 | ✅ | ✅ |
| Журналы приходов и расходов / 出入库记录 | ✅ | ❌ (403) |
| Поставщики / 供应商 | ✅ | ❌ (403) |
| Оповещения о низком запасе / 低库存提醒 | ✅ | ❌ |
| Управление пользователями / 用户管理 | ✅ | ❌ (403) |
| Стандартная админка Django / Django 后台 | ✅ (`is_staff`) | ❌ |

Справочники товаров и складов ведутся в стандартной административной панели Django
(`/admin/`). Пользователи с ролью `admin` получают доступ к ней автоматически.

商品和仓库的基础资料在 Django 后台（`/admin/`）中维护；角色为 `admin` 的用户会自动
获得后台访问权限。

---

## 4. Технологии / 技术栈

- Python 3.13, Django 6.1.1, SQLite 3
- 5 моделей, 2 миграции, 16 маршрутов, 15 HTML-шаблонов, 15 автоматических тестов
- Django Templates + собственный CSS, Django auth, пользовательская модель `User`
  (`AbstractUser` + `role`)
- Транзакционная логика остатков: `transaction.atomic()` + `select_for_update()`,
  проверки целостности через `CheckConstraint`
- Разграничение доступа: `@login_required` и собственный декоратор `@admin_required`

中文说明：后端使用 Django 6.1.1 与 SQLite；库存更新使用事务和行锁；自定义用户模型
扩展了角色字段；权限通过登录检查和 `admin_required` 装饰器控制；业务逻辑集中在
`services.py` 中。

---

## 5. Структура базы данных / 数据库结构

| Модель / 模型 | Назначение / 用途 | Ключевые поля и правила / 关键字段与规则 |
|---|---|---|
| `User` | Пользователь / 用户 | `username`, `password`, `real_name`, `role` (`admin`/`keeper`), `phone`, `email`, `is_active`; наследует `AbstractUser` |
| `Product` | Товар / 商品 | `name`, `sku` (unique), `price` Decimal(10,2), `category_name`, `unit` |
| `Warehouse` | Склад / 仓库 | `name`, `address`, `manager`, `phone` |
| `StockMovement` | Движение запасов / 库存流水 | `date`, `movement_type` (`IN`/`OUT`), `product`, `warehouse`, `operator`, `quantity` (> 0), `supplier_name`, `recipient`, `remark` |
| `Stock` | Остаток / 库存 | `product`, `warehouse`, `quantity` (≥ 0), `updated_at`; `UNIQUE(product, warehouse)` |

```mermaid
erDiagram
    USER ||--o{ STOCKMOVEMENT : operator
    PRODUCT ||--o{ STOCKMOVEMENT : product
    WAREHOUSE ||--o{ STOCKMOVEMENT : warehouse
    PRODUCT ||--o{ STOCK : product
    WAREHOUSE ||--o{ STOCK : warehouse

    USER {
        int id PK
        string username
        string real_name
        string role
        string phone
        string email
    }
    PRODUCT {
        int id PK
        string name
        string sku
        decimal price
        string category_name
        string unit
    }
    WAREHOUSE {
        int id PK
        string name
        string address
        string manager
        string phone
    }
    STOCKMOVEMENT {
        int id PK
        date date
        string movement_type
        int quantity
        string supplier_name
        string recipient
        string remark
    }
    STOCK {
        int id PK
        int quantity
        datetime updated_at
    }
```

**Русский:** все внешние ключи используют `on_delete=PROTECT`; категория и поставщик
хранятся строками (`category_name`, `supplier_name`), отдельных таблиц для них нет;
`StockMovement.quantity > 0` и `Stock.quantity >= 0` задаются через `CheckConstraint`.

**中文：** 所有外键均为 `on_delete=PROTECT`；分类和供应商直接保存为字符串，没有单独的表；
通过 `CheckConstraint` 保证出入库数量大于 0、库存不小于 0；库存表对「商品 + 仓库」唯一。

---

## 6. Страницы приложения / 页面说明

| URL | Страница / 页面 | Назначение / 用途 |
|---|---|---|
| `/` | Главная / 首页 | Статистика склада, быстрые действия, последние операции |
| `/products/` | Список товаров / 商品列表 | Каталог товаров с суммарным остатком и фильтром по категории |
| `/products/<int:pk>/` | Карточка товара / 商品详情 | Остатки по складам и последние операции по товару |
| `/categories/` | Категории / 分类 | Группировка товаров по `category_name` |
| `/warehouses/` | Склады / 仓库 | Список складов, число позиций и общий объём |
| `/suppliers/` | Поставщики / 供应商 | Сводка поставщиков по приходам (администратор) |
| `/receipts/` | Журнал приходов / 入库记录 | История приходов (администратор) |
| `/receipts/create/` | Форма прихода / 入库登记 | Создание движения `IN` |
| `/shipments/` | Журнал расходов / 出库记录 | История расходов (администратор) |
| `/shipments/create/` | Форма расхода / 出库登记 | Создание движения `OUT` с проверкой остатка |
| `/stocks/` | Остатки / 库存 | Остатки с фильтром по складу и отметкой низкого запаса |
| `/login/`, `/logout/` | Вход и выход / 登录与退出 | Аутентификация |
| `/users/`, `/users/create/`, `/users/<int:pk>/edit/` | Пользователи / 用户管理 | Просмотр, создание и редактирование пользователей (администратор) |
| `/admin/` | Админка Django / Django 后台 | Управление справочниками и моделями |

---

## 7. Структура проекта / 项目结构

```text
warehouse/
├── manage.py
├── requirements.txt
├── .gitignore
├── warehouse/                  # настройки проекта / 项目配置
│   ├── settings.py
│   ├── urls.py
│   └── ...
└── warehouses/                 # приложение / 应用
    ├── admin.py
    ├── decorators.py
    ├── forms.py
    ├── models.py
    ├── services.py
    ├── tests.py
    ├── urls.py
    ├── views.py
    ├── migrations/
    │   ├── 0001_initial.py
    │   └── 0002_alter_product_options_alter_stock_options_and_more.py
    ├── static/warehouses/style.css
    └── templates/
        ├── 403.html
        ├── registration/login.html
        └── warehouses/
            ├── base.html
            ├── index.html
            └── ...
```

`db.sqlite3` в репозиторий не входит (указан в `.gitignore`). Демо-данных в проекте нет.

`db.sqlite3` 已加入 `.gitignore`，不会上传；仓库中不包含演示数据。

---

## 8. Запуск / 运行说明

**Требования:** Python 3.10+ (проверено на 3.13), pip. Требуется доступ в интернет для
установки зависимостей.

```bash
git clone https://github.com/FG-DBX/warehouse.git
cd warehouse

python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Откройте в браузере:

- приложение — http://127.0.0.1:8000/
- административная панель — http://127.0.0.1:8000/admin/

После входа создайте товар и склад в `/admin/`, затем оформите приход на странице
`/receipts/create/` и расход на `/shipments/create/`.

中文步骤：克隆仓库 → 创建并激活虚拟环境 → `pip install -r requirements.txt` →
`python manage.py migrate` → `python manage.py createsuperuser`（按提示设置管理员账号密码）
→ `python manage.py runserver` → 浏览器访问 `http://127.0.0.1:8000/`。登录后先在
`/admin/` 中创建商品和仓库，再到 `/receipts/create/` 办理入库。

> Учётные данные администратора в репозитории не хранятся — создайте своего
> суперпользователя командой `createsuperuser`.
>
> 管理员账号密码不会保存在仓库中，请用 `createsuperuser` 自行创建。

---

## 9. Тесты / 自动测试

```bash
python manage.py check
python manage.py test warehouses
```

Ожидаемый результат: `System check identified no issues (0 silenced)` и
`Ran 15 tests ... OK`. Тесты проверяют обязательный вход, права ролей, изменение
остатков при приходе и расходе, отказ при нехватке запаса, видимость оповещений
и управление пользователями.

中文：`manage.py check` 无问题；`manage.py test warehouses` 运行 15 个测试并全部通过，
覆盖登录要求、角色权限、入库出库更新库存、库存不足拒绝、低库存提示和用户管理。

---

## 10. Репозиторий / 仓库地址

https://github.com/FG-DBX/warehouse
