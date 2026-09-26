from django.http import HttpResponse

def index(request):
    return HttpResponse("Главная страница системы складского учёта")

def product_list(request):
    return HttpResponse("Список товаров")

def product_detail(request, pk):
    return HttpResponse(f"Карточка товара ID={pk}")

def category_list(request):
    return HttpResponse("Список категорий")

def warehouse_list(request):
    return HttpResponse("Список складов")

def supplier_list(request):
    return HttpResponse("Список поставщиков")

def receipt_list(request):
    return HttpResponse("Список приходов")

def receipt_create(request):
    return HttpResponse("Создание прихода")

def shipment_list(request):
    return HttpResponse("Список расходов")

def shipment_create(request):
    return HttpResponse("Создание расхода")

def stock_list(request):
    return HttpResponse("Остатки на складах")