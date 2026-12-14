from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import StockMovement, User


class LoginForm(AuthenticationForm):
    """Форма входа с двуязычными подписями."""

    error_messages = {
        'invalid_login': 'Неверный логин или пароль. / 用户名或密码错误',
        'inactive': 'Учётная запись отключена. / 该账号已被停用',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Логин / 用户名'
        self.fields['password'].label = 'Пароль / 密码'


class StockMovementForm(forms.ModelForm):
    """Форма прихода (IN) или расхода (OUT) товара."""

    class Meta:
        model = StockMovement
        fields = ['date', 'product', 'warehouse', 'quantity', 'supplier_name', 'recipient', 'remark']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'quantity': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, *args, movement_type=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.movement_type = movement_type
        # Поле, относящееся только к противоположной операции, убираем из формы
        if movement_type == StockMovement.TYPE_IN:
            del self.fields['recipient']
        elif movement_type == StockMovement.TYPE_OUT:
            del self.fields['supplier_name']
        if not self.instance.pk:
            self.fields['date'].initial = timezone.localdate()
        self.fields['product'].empty_label = '— выберите товар / 请选择商品 —'
        self.fields['warehouse'].empty_label = '— выберите склад / 请选择仓库 —'


class UserCreateForm(UserCreationForm):
    """Создание пользователя администратором."""

    field_order = [
        'username', 'real_name', 'role', 'phone', 'email',
        'password1', 'password2', 'is_active',
    ]

    error_messages = {
        'password_mismatch': 'Пароли не совпадают. / 两次输入的密码不一致',
    }

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'real_name', 'role', 'phone', 'email', 'is_active')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Логин / 用户名'
        self.fields['email'].label = 'Электронная почта / 邮箱'
        self.fields['password1'].label = 'Пароль / 密码'
        self.fields['password2'].label = 'Подтверждение пароля / 确认密码'
        self.fields['is_active'].label = 'Активен / 启用'

    def save(self, commit=True):
        user = super().save(commit=False)
        # Роль admin получает доступ к стандартной админке (товары/склады)
        is_admin_role = user.role == User.ROLE_ADMIN
        user.is_staff = is_admin_role
        user.is_superuser = is_admin_role
        if commit:
            user.save()
        return user


class UserUpdateForm(forms.ModelForm):
    """Редактирование пользователя администратором."""

    class Meta:
        model = User
        fields = ['real_name', 'role', 'phone', 'email', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].label = 'Электронная почта / 邮箱'
        self.fields['is_active'].label = 'Активен / 启用'

    def save(self, commit=True):
        user = super().save(commit=False)
        is_admin_role = user.role == User.ROLE_ADMIN
        user.is_staff = is_admin_role
        user.is_superuser = is_admin_role
        if commit:
            user.save()
        return user
