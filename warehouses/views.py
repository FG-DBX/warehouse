from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Sum
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import admin_required
from .forms import StockMovementForm, UserCreateForm, UserUpdateForm
from .models import Product, Stock, StockMovement, User, Warehouse
from .services import LOW_STOCK_THRESHOLD, InsufficientStock, register_movement


# ---------------------------------------------------------------------------
# Общие страницы (доступны всем авторизованным пользователям)
# ---------------------------------------------------------------------------

@login_required
def index(request):
    is_admin = request.user.is_admin
    context = {
        'product_count': Product.objects.count(),
        'warehouse_count': Warehouse.objects.count(),
        'stock_position_count': Stock.objects.count(),
        'total_quantity': Stock.objects.aggregate(total=Sum('quantity'))['total'] or 0,
        'is_admin': is_admin,
    }
    if is_admin:
        context['low_stock_count'] = Stock.objects.filter(quantity__lt=LOW_STOCK_THRESHOLD).count()
        context['low_threshold'] = LOW_STOCK_THRESHOLD
        context['recent_movements'] = StockMovement.objects.select_related(
            'product', 'warehouse', 'operator'
        ).order_by('-date', '-id')[:5]
    return render(request, 'warehouses/index.html', context)


@login_required
def product_list(request):
    products = Product.objects.annotate(total_stock=Sum('stocks__quantity'))
    category_filter = None
    if 'category' in request.GET:
        category_filter = request.GET.get('category', '')
        products = products.filter(category_name=category_filter)
    context = {
        'products': products,
        'category_filter': category_filter,
    }
    return render(request, 'warehouses/product_list.html', context)


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    context = {
        'product': product,
        'stocks': product.stocks.select_related('warehouse'),
        'movements': product.movements.select_related('warehouse', 'operator')[:20],
        'low_threshold': LOW_STOCK_THRESHOLD,
        'show_low_alerts': request.user.is_admin,
    }
    return render(request, 'warehouses/product_detail.html', context)


@login_required
def category_list(request):
    categories = (
        Product.objects.values('category_name')
        .annotate(product_count=Count('id'))
        .order_by('category_name')
    )
    return render(request, 'warehouses/category_list.html', {'categories': categories})


@login_required
def warehouse_list(request):
    warehouses = Warehouse.objects.annotate(
        stock_position_count=Count('stocks'),
        total_quantity=Sum('stocks__quantity'),
    )
    return render(request, 'warehouses/warehouse_list.html', {'warehouses': warehouses})


@admin_required
def supplier_list(request):
    suppliers = (
        StockMovement.objects.filter(movement_type=StockMovement.TYPE_IN)
        .exclude(supplier_name='')
        .values('supplier_name')
        .annotate(
            deliveries=Count('id'),
            total_quantity=Sum('quantity'),
            last_date=Max('date'),
        )
        .order_by('supplier_name')
    )
    return render(request, 'warehouses/supplier_list.html', {'suppliers': suppliers})


@admin_required
def receipt_list(request):
    receipts = (
        StockMovement.objects.filter(movement_type=StockMovement.TYPE_IN)
        .select_related('product', 'warehouse', 'operator')
        .order_by('-date', '-id')
    )
    return render(request, 'warehouses/receipt_list.html', {'receipts': receipts})


@login_required
def _handle_movement_create(request, movement_type, title, list_url_name, success_text):
    is_admin = request.user.is_admin
    if request.method == 'POST':
        form = StockMovementForm(request.POST, movement_type=movement_type)
        if form.is_valid():
            try:
                register_movement(
                    movement_type=movement_type,
                    operator=request.user,
                    **form.cleaned_data,
                )
            except InsufficientStock as exc:
                form.add_error(
                    'quantity',
                    f'Недостаточно запаса: доступно {exc.available}, '
                    f'запрошено {exc.requested}. '
                    f'/ 库存不足：现有 {exc.available}，请求 {exc.requested}',
                )
            else:
                messages.success(request, success_text)
                # Кладовщик не видит журнал операций — возвращаем его к остаткам
                return redirect(list_url_name if is_admin else 'stock_list')
    else:
        form = StockMovementForm(movement_type=movement_type)

    context = {
        'form': form,
        'title': title,
        'submit_label': 'Оформить приход / 入库登记' if movement_type == StockMovement.TYPE_IN else 'Оформить расход / 出库登记',
        'cancel_url_name': list_url_name if is_admin else 'stock_list',
    }
    return render(request, 'warehouses/movement_form.html', context)


@login_required
def receipt_create(request):
    return _handle_movement_create(
        request,
        StockMovement.TYPE_IN,
        'Регистрация прихода / 入库登记',
        'receipt_list',
        'Приход успешно оформлен, остаток увеличен. / 入库成功，库存已增加',
    )


@admin_required
def shipment_list(request):
    shipments = (
        StockMovement.objects.filter(movement_type=StockMovement.TYPE_OUT)
        .select_related('product', 'warehouse', 'operator')
        .order_by('-date', '-id')
    )
    return render(request, 'warehouses/shipment_list.html', {'shipments': shipments})


@login_required
def shipment_create(request):
    return _handle_movement_create(
        request,
        StockMovement.TYPE_OUT,
        'Регистрация расхода / 出库登记',
        'shipment_list',
        'Расход успешно оформлен, остаток уменьшен. / 出库成功，库存已减少',
    )


@login_required
def stock_list(request):
    stocks = Stock.objects.select_related('product', 'warehouse').order_by(
        'warehouse__name', 'product__name'
    )
    try:
        selected_warehouse = int(request.GET.get('warehouse') or 0)
    except (TypeError, ValueError):
        selected_warehouse = 0
    if selected_warehouse:
        stocks = stocks.filter(warehouse_id=selected_warehouse)

    show_low_alerts = request.user.is_admin
    stock_rows = list(stocks)
    for stock in stock_rows:
        stock.is_low = stock.quantity < LOW_STOCK_THRESHOLD

    context = {
        'stocks': stock_rows,
        'warehouses': Warehouse.objects.all(),
        'selected_warehouse': selected_warehouse,
        'low_threshold': LOW_STOCK_THRESHOLD,
        'show_low_alerts': show_low_alerts,
    }
    return render(request, 'warehouses/stock_list.html', context)


# ---------------------------------------------------------------------------
# Управление пользователями (только администратор)
# ---------------------------------------------------------------------------

@admin_required
def user_list(request):
    users = User.objects.order_by('username')
    return render(request, 'warehouses/user_list.html', {'users': users})


@admin_required
def user_create(request):
    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Пользователь {user.username} создан. / 用户 {user.username} 已创建')
            return redirect('user_list')
    else:
        form = UserCreateForm()
    context = {
        'form': form,
        'title': 'Новый пользователь / 新建用户',
        'submit_label': 'Создать / 创建',
    }
    return render(request, 'warehouses/user_form.html', context)


@admin_required
def user_edit(request, pk):
    target = get_object_or_404(User, pk=pk)
    editing_self = target == request.user

    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=target)
    else:
        form = UserUpdateForm(instance=target)

    if editing_self:
        # Администратор не может снять с себя роль/деактивировать себя
        form.fields['role'].disabled = True
        form.fields['is_active'].disabled = True

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Данные пользователя {target.username} сохранены. / 用户 {target.username} 的资料已保存')
        return redirect('user_list')

    context = {
        'form': form,
        'title': f'Пользователь: {target.username} / 编辑用户',
        'submit_label': 'Сохранить / 保存',
        'editing_self': editing_self,
    }
    return render(request, 'warehouses/user_form.html', context)
