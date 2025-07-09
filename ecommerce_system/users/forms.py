from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile, UserAddress
from django.contrib.auth.password_validation import validate_password

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=False)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].help_text = None
        self.fields['password2'].help_text = None
        self.fields['password1'].validators = []
        self.fields['password2'].validators = []
        self.fields['username'].validators = []
        self.fields['username'].min_length = 1
        self.fields['password1'].min_length = 1
        self.fields['password2'].min_length = 1

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("两次输入的密码不匹配")
        return password2

    def _post_clean(self):
        super()._post_clean()
        if 'password1' in self.cleaned_data:
            try:
                self.instance.password = self.cleaned_data['password1']
            except Exception:
                pass

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']

class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField()
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']

class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['phone_number', 'address', 'profile_picture']

class UserAddressForm(forms.ModelForm):
    """用户地址表单"""
    # 省份选项
    PROVINCE_CHOICES = [
        ('', '请选择省份'),
        ('北京市', '北京市'),
        ('上海市', '上海市'),
        ('天津市', '天津市'),
        ('重庆市', '重庆市'),
        ('河北省', '河北省'),
        ('山西省', '山西省'),
        ('辽宁省', '辽宁省'),
        ('吉林省', '吉林省'),
        ('黑龙江省', '黑龙江省'),
        ('江苏省', '江苏省'),
        ('浙江省', '浙江省'),
        ('安徽省', '安徽省'),
        ('福建省', '福建省'),
        ('江西省', '江西省'),
        ('山东省', '山东省'),
        ('河南省', '河南省'),
        ('湖北省', '湖北省'),
        ('湖南省', '湖南省'),
        ('广东省', '广东省'),
        ('海南省', '海南省'),
        ('四川省', '四川省'),
        ('贵州省', '贵州省'),
        ('云南省', '云南省'),
        ('陕西省', '陕西省'),
        ('甘肃省', '甘肃省'),
        ('青海省', '青海省'),
        ('台湾省', '台湾省'),
        ('内蒙古自治区', '内蒙古自治区'),
        ('广西壮族自治区', '广西壮族自治区'),
        ('西藏自治区', '西藏自治区'),
        ('宁夏回族自治区', '宁夏回族自治区'),
        ('新疆维吾尔自治区', '新疆维吾尔自治区'),
        ('香港特别行政区', '香港特别行政区'),
        ('澳门特别行政区', '澳门特别行政区'),
    ]
    
    # 使用下拉选择框代替文本输入框
    province = forms.ChoiceField(choices=PROVINCE_CHOICES, label='省份')
    
    class Meta:
        model = UserAddress
        fields = ['receiver_name', 'phone_number', 'province', 'city', 'district', 'address_detail', 'is_default']
        widgets = {
            'receiver_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入收件人姓名'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入联系电话'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入城市'}),
            'district': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入区/县'}),
            'address_detail': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入详细地址，如街道、门牌号等'}),
            'is_default': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        
    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number']
        if not phone.isdigit() or len(phone) != 11:
            raise forms.ValidationError('请输入有效的11位手机号码')
        return phone 