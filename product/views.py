from django.shortcuts import render, redirect , get_object_or_404
from .models import Product, Category

def product_list(request):
    products = Product.objects.all()
    categories = Category.objects.all()
    query = request.GET.get('q')
    category_id = request.GET.get('category')

    if query:
        products = products.filter(name__icontains=query)
    if category_id:
        products = products.filter(category__id=category_id)
        
    return render(request, 'product/product_list.html' , {
        'products': products,
        'categories': categories,
        'selected_category': int(category_id) if category_id else None,
    })

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'product/product_detail.html', {'product': product})
