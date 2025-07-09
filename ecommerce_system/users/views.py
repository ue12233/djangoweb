from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from .forms import UserRegistrationForm, UserProfileForm, UserAddressForm
from .models import UserAddress
from django.http import JsonResponse

# Create your views here.

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '注册成功！')
            return redirect('/')
        else:
            # 显示具体的错误信息
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = UserRegistrationForm()
    return render(request, 'users/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, '登录成功！')
                return redirect('/')
    else:
        form = AuthenticationForm()
    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, '已成功退出登录！')
    return redirect('/')

@login_required
def profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '个人资料已更新！')
            return redirect('users:profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    # 获取用户的地址列表
    addresses = UserAddress.objects.filter(user=request.user)
    
    return render(request, 'users/profile.html', {
        'form': form,
        'addresses': addresses
    })

@login_required
def address_list(request):
    """用户地址列表"""
    addresses = UserAddress.objects.filter(user=request.user)
    return render(request, 'users/address_list.html', {'addresses': addresses})

@login_required
def address_create(request):
    """创建新地址"""
    if request.method == 'POST':
        form = UserAddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            address.save()
            messages.success(request, '地址添加成功！')
            return redirect('users:address_list')
        else:
            # 显示表单验证错误
            print(f"表单验证错误: {form.errors}")
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = UserAddressForm()
    
    return render(request, 'users/address_form.html', {'form': form, 'title': '添加新地址'})

@login_required
def address_edit(request, address_id):
    """编辑地址"""
    address = get_object_or_404(UserAddress, id=address_id, user=request.user)
    
    if request.method == 'POST':
        form = UserAddressForm(request.POST, instance=address)
        if form.is_valid():
            form.save()
            messages.success(request, '地址更新成功！')
            return redirect('users:address_list')
    else:
        form = UserAddressForm(instance=address)
    
    return render(request, 'users/address_form.html', {'form': form, 'title': '编辑地址'})

@login_required
def address_delete(request, address_id):
    """删除地址"""
    address = get_object_or_404(UserAddress, id=address_id, user=request.user)
    
    if request.method == 'POST':
        address.delete()
        messages.success(request, '地址已删除！')
        return redirect('users:address_list')
    
    return render(request, 'users/address_confirm_delete.html', {'address': address})

@login_required
def set_default_address(request, address_id):
    """设置默认地址"""
    address = get_object_or_404(UserAddress, id=address_id, user=request.user)
    
    # 将其他地址设为非默认
    UserAddress.objects.filter(user=request.user).update(is_default=False)
    
    # 设置当前地址为默认
    address.is_default = True
    address.save()
    
    messages.success(request, '默认地址已更新！')
    return redirect('users:address_list')

@login_required
def address_json(request, address_id):
    """返回地址的JSON数据，用于AJAX请求"""
    try:
        address = UserAddress.objects.get(id=address_id, user=request.user)
        return JsonResponse({
            'id': address.id,
            'receiver_name': address.receiver_name,
            'phone_number': address.phone_number,
            'full_address': address.full_address(),
            'is_default': address.is_default
        })
    except UserAddress.DoesNotExist:
        return JsonResponse({'error': '地址不存在'}, status=404)
