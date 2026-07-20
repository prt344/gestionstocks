from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone

from .models import Product, StockMovement, StockBatch, Alert
from .forms import ProductForm, StockMovementForm, StockBatchForm

def _update_alerts():
    # Crée des alertes pour seuil bas et lots périmés
    for p in Product.objects.all():
        if p.current_stock < p.min_stock:
            Alert.objects.get_or_create(product=p, message="Stock sous le seuil minimal.", resolved=False)
        expired = p.batches.filter(expires_at__lt=timezone.now().date())
        if expired.exists():
            Alert.objects.get_or_create(product=p, message="Lot périmé détecté.", resolved=False)

def dashboard(request):
    products = Product.objects.all()
    total_in = StockMovement.objects.filter(movement_type='IN').aggregate(Sum('quantity'))['quantity__sum'] or 0
    total_out = StockMovement.objects.filter(movement_type='OUT').aggregate(Sum('quantity'))['quantity__sum'] or 0
    total_exp = StockMovement.objects.filter(movement_type='EXP').aggregate(Sum('quantity'))['quantity__sum'] or 0
    total_stock = sum(p.current_stock for p in products)
    _update_alerts()
    alerts = Alert.objects.filter(resolved=False)
    perishable_count = products.filter(is_perishable=True).count()

    context = {
        'products': products,
        'total_in': total_in,
        'total_out': total_out,
        'total_exp': total_exp,
        'total_stock': total_stock,
        'alerts': alerts,
        'perishable_count': perishable_count,
        'alert_count': alerts.count(),
    }
    return render(request, 'inventory/dashboard.html', context)

def product_list(request):
    q = request.GET.get('q', '')
    products = Product.objects.all().order_by('name')
    if q:
        products = products.filter(Q(name__icontains=q) | Q(sku__icontains=q))
    return render(request, 'inventory/product_list.html', {'products': products, 'q': q})

def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Produit créé avec succès.")
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'inventory/product_form.html', {'form': form, 'title': 'Nouveau produit'})

def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Produit modifié avec succès.")
            return redirect('product_detail', pk=pk)
    else:
        form = ProductForm(instance=product)
    return render(request, 'inventory/product_form.html', {'form': form, 'title': 'Modifier produit'})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    movements = product.movements.select_related('batch').all()
    batches = product.batches.all()
    return render(request, 'inventory/product_detail.html', {'product': product, 'movements': movements, 'batches': batches})

def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.info(request, "Produit supprimé.")
        return redirect('product_list')
    return redirect('product_detail', pk=pk)

def movement_list(request):
    movements = StockMovement.objects.select_related('product', 'batch').all()
    return render(request, 'inventory/movement_list.html', {'movements': movements})

def movement_create(request):
    if request.method == 'POST':
        form = StockMovementForm(request.POST)
        if form.is_valid():
            mv = form.save(commit=False)

            # ⚠️ Créer ou récupérer le produit AVANT clean()
            product_name = form.cleaned_data.get('product_name')
            product, created = Product.objects.get_or_create(
                name=product_name,
                defaults={
                    "product_type": "MAIS",   # valeur par défaut
                    "unit": "KG",
                    "sku": f"SKU-{int(timezone.now().timestamp())}",
                    "min_stock": 0,
                    "is_perishable": True,
                }
            )
            mv.product = product

            # Poids unitaire si renseigné
            unit_weight_kg = form.cleaned_data.get('unit_weight_kg')
            if unit_weight_kg is not None:
                mv.unit_weight_kg = unit_weight_kg

            # Créer un lot si champ rempli
            new_batch_code = form.cleaned_data.get('new_batch_code')
            if new_batch_code:
                batch = StockBatch.objects.create(
                    product=mv.product,
                    received_at=timezone.now().date(),
                    quantity=mv.quantity
                )
                mv.batch = batch

            # Validation stock (OUT/EXP)
            try:
                mv.clean()
            except Exception as e:
                messages.error(request, str(e))
                return render(request, 'inventory/movement_form.html', {'form': form, 'title': 'Nouveau mouvement'})

            mv.save()

            # Mettre à jour le produit avec le poids unitaire si renseigné
            if unit_weight_kg is not None and product.unit_weight_kg != unit_weight_kg:
                product.unit_weight_kg = unit_weight_kg
                product.save(update_fields=["unit_weight_kg"])

            messages.success(request, "Mouvement enregistré avec succès.")
            return redirect('movement_list')
    else:
        form = StockMovementForm()
    return render(request, 'inventory/movement_form.html', {'form': form, 'title': 'Nouveau mouvement'})

def movement_delete(request, pk):
    mv = get_object_or_404(StockMovement, pk=pk)
    if request.method == 'POST':
        mv.delete()
        messages.info(request, "Mouvement supprimé.")
        return redirect('movement_list')
    return redirect('movement_list')

def batch_create(request):
    if request.method == 'POST':
        form = StockBatchForm(request.POST)
        if form.is_valid():
            batch = form.save()
            # Crée automatiquement un mouvement d'entrée lié au lot
            StockMovement.objects.create(
                product=batch.product,
                movement_type='IN',
                quantity=batch.quantity,
                batch=batch,
                note="Réception automatique du lot",
                unit_weight_kg=batch.product.unit_weight_kg or None
            )
            messages.success(request, "Lot enregistré et stock mis à jour.")
            return redirect('product_detail', pk=batch.product.pk)
    else:
        form = StockBatchForm()
    return render(request, 'inventory/movement_form.html', {'form': form, 'title': 'Nouveau lot'})

def alert_resolve(request, pk):
    alert = get_object_or_404(Alert, pk=pk)
    alert.resolved = True
    alert.save()
    messages.info(request, "Alerte résolue.")
    return redirect('dashboard')
