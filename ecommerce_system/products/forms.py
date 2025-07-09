from django import forms
from .models import Product, Category, CartItem, Order, ProductReview, ReviewImage
from django.forms import inlineformset_factory
from users.models import UserAddress

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'description', 'price', 'category', 'image', 'stock', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']

class ProductReviewForm(forms.ModelForm):
    RATING_CHOICES = [(1, '1'), (2, '2'), (3, '3'), (4, '4'), (5, '5')]
    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        required=True,
        label='评分'
    )
    
    class Meta:
        model = ProductReview
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }

ReviewImageFormSet = inlineformset_factory(
    ProductReview,
    ReviewImage,
    fields=['image'],
    extra=5,
    max_num=5,
    can_delete=True
)

class ProductSearchForm(forms.Form):
    query = forms.CharField(required=False, label='搜索')
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        label='分类'
    )
    min_price = forms.DecimalField(
        required=False,
        label='最低价格',
        decimal_places=2
    )
    max_price = forms.DecimalField(
        required=False,
        label='最高价格',
        decimal_places=2
    )
    sort_by = forms.ChoiceField(
        choices=[
            ('price_asc', '价格从低到高'),
            ('price_desc', '价格从高到低'),
            ('name_asc', '名称A-Z'),
            ('name_desc', '名称Z-A'),
            ('rating_desc', '评分最高'),
            ('created_desc', '最新上架'),
        ],
        required=False,
        label='排序方式'
    )

class CartItemForm(forms.ModelForm):
    class Meta:
        model = CartItem
        fields = ['quantity']
        widgets = {
            'quantity': forms.NumberInput(attrs={'min': 1})
        }

class OrderForm(forms.ModelForm):
    address_id = forms.ModelChoiceField(
        queryset=UserAddress.objects.none(),  # 初始为空，在视图中设置
        required=False,
        label='选择收货地址',
        widget=forms.Select(attrs={'class': 'form-select mb-3'})
    )
    
    class Meta:
        model = Order
        fields = ['shipping_address', 'contact_phone', 'notes']
        widgets = {
            'shipping_address': forms.Textarea(attrs={'rows': 3}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': '可选填写订单备注'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and not user.is_anonymous:
            self.fields['address_id'].queryset = UserAddress.objects.filter(user=user)
            # 如果用户有默认地址，预选
            default_address = UserAddress.objects.filter(user=user, is_default=True).first()
            if default_address:
                self.fields['address_id'].initial = default_address.id
                
            # 如果没有地址，隐藏选择字段
            if not UserAddress.objects.filter(user=user).exists():
                self.fields['address_id'].widget = forms.HiddenInput()

    def clean_contact_phone(self):
        phone = self.cleaned_data['contact_phone']
        if not phone.isdigit() or len(phone) != 11:
            raise forms.ValidationError('请输入有效的11位手机号码')
        return phone

    def clean_notes(self):
        notes = self.cleaned_data.get('notes', '')
        return notes.strip() if notes else ''
        
    def clean(self):
        cleaned_data = super().clean()
        address_id = cleaned_data.get('address_id')
        
        # 如果选择了地址，自动填充地址和电话
        if address_id:
            address = UserAddress.objects.get(id=address_id.id)
            cleaned_data['shipping_address'] = address.full_address()
            cleaned_data['contact_phone'] = address.phone_number
            
        return cleaned_data 