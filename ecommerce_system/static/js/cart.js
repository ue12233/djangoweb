/**
 * 购物车功能相关的JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    // 获取CSRF令牌
    function getCsrfToken() {
        const csrfElement = document.querySelector('meta[name="csrf-token"]');
        if (csrfElement) {
            return csrfElement.getAttribute('content');
        }
        
        // 尝试从cookie中获取
        return getCookie('csrftoken');
    }
    
    // 获取cookie的辅助函数
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    
    // 更新导航栏购物车数量
    function updateCartBadge(count) {
        // 更新导航栏购物车徽章
        const cartBadges = document.querySelectorAll('.nav-link .badge');
        if (cartBadges.length > 0) {
            cartBadges.forEach(badge => {
                badge.textContent = count;
                badge.style.display = count > 0 ? 'inline-block' : 'none';
            });
        }
        
        // 更新浮动购物车徽章
        const floatingBadge = document.querySelector('.floating-cart-badge');
        if (floatingBadge) {
            floatingBadge.textContent = count;
            floatingBadge.style.display = count > 0 ? 'flex' : 'none';
        } else if (count > 0) {
            // 如果徽章不存在但有商品，创建一个新的徽章
            const floatingCart = document.querySelector('.floating-cart .btn');
            if (floatingCart) {
                const newBadge = document.createElement('span');
                newBadge.className = 'floating-cart-badge';
                newBadge.textContent = count;
                floatingCart.appendChild(newBadge);
            }
        }
    }
    
    // 添加到购物车动画
    function animateCartButton() {
        // 触发自定义事件
        document.dispatchEvent(new CustomEvent('cart:updated'));
    }
    
    // 保存按钮原始内容
    function saveButtonContent(button) {
        if (!button.dataset.originalContent) {
            button.dataset.originalContent = button.innerHTML;
        }
    }
    
    // 恢复按钮原始内容
    function restoreButtonContent(button) {
        if (button.dataset.originalContent) {
            button.innerHTML = button.dataset.originalContent;
        }
    }
    
    // 设置按钮加载状态
    function setButtonLoading(button) {
        saveButtonContent(button);
        button.disabled = true;
        button.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> 添加中...';
    }
    
    // 设置按钮成功状态
    function setButtonSuccess(button) {
        button.disabled = false;
        button.innerHTML = '<i class="bi bi-check2"></i> 已添加';
        button.classList.remove('btn-primary');
        button.classList.add('btn-success');
        
        // 2秒后恢复原始状态
        setTimeout(() => {
            restoreButtonContent(button);
            button.classList.remove('btn-success');
            button.classList.add('btn-primary');
        }, 2000);
    }
    
    // 设置按钮错误状态
    function setButtonError(button) {
        button.disabled = false;
        restoreButtonContent(button);
    }
    
    // 绑定添加到购物车按钮
    const addToCartButtons = document.querySelectorAll('.add-to-cart-btn');
    if (addToCartButtons.length > 0) {
        addToCartButtons.forEach(button => {
            button.addEventListener('click', function(e) {
                // 如果按钮在表单内，不阻止默认行为
                if (!this.closest('form')) {
                    e.preventDefault();
                    
                    const productId = this.getAttribute('data-product-id');
                    const quantity = parseInt(this.getAttribute('data-quantity') || '1');
                    
                    if (productId) {
                        addToCart(productId, quantity, this);
                    }
                }
            });
        });
    }
    
    // AJAX添加到购物车
    function addToCart(productId, quantity = 1, buttonElement = null) {
        const csrfToken = getCsrfToken();
        
        // 如果有按钮元素，设置加载状态
        if (buttonElement) {
            setButtonLoading(buttonElement);
        }
        
        fetch(`/products/cart/add/${productId}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: `quantity=${quantity}`,
            credentials: 'same-origin'
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! Status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                // 显示成功消息
                showToast('success', data.message);
                
                // 更新购物车计数
                updateCartBadge(data.total_items);
                
                // 添加动画效果
                animateCartButton();
                
                // 如果有按钮元素，设置成功状态
                if (buttonElement) {
                    setButtonSuccess(buttonElement);
                }
            } else {
                showToast('danger', data.message || '添加到购物车失败');
                
                // 如果有按钮元素，恢复原始状态
                if (buttonElement) {
                    setButtonError(buttonElement);
                }
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('danger', '添加到购物车时出错');
            
            // 如果有按钮元素，恢复原始状态
            if (buttonElement) {
                setButtonError(buttonElement);
            }
        });
    }
    
    // 显示Toast消息
    function showToast(type, message) {
        // 查找现有的toast容器，如果不存在则创建
        let toastContainer = document.querySelector('.toast-container');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
            document.body.appendChild(toastContainer);
        }
        
        // 创建新的toast
        const toastId = 'toast-' + Date.now();
        const toastHtml = `
            <div id="${toastId}" class="toast align-items-center text-white bg-${type} border-0" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
            </div>
        `;
        
        // 添加toast到容器
        toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        
        // 初始化并显示toast
        const toastElement = document.getElementById(toastId);
        const toast = new bootstrap.Toast(toastElement, {
            delay: 3000
        });
        toast.show();
        
        // 自动移除toast
        toastElement.addEventListener('hidden.bs.toast', function() {
            toastElement.remove();
        });
    }
}); 