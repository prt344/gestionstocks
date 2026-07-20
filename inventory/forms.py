from django import forms
from .models import Product, StockMovement, StockBatch

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'product_type', 'unit', 'unit_weight_kg', 'sku', 'min_stock', 'is_perishable', 'expires_in_days']
        labels = {
            'name': 'Nom du produit',
            'product_type': 'Type de produit',
            'unit': 'Unité',
            'unit_weight_kg': 'Poids unitaire (kg)',
            'sku': 'Code SKU',
            'min_stock': 'Stock minimum',
            'is_perishable': 'Produit périssable',
            'expires_in_days': 'Durée de conservation (jours)',
        }
        help_texts = {
            'sku': 'Identifiant unique du produit (ex: SKU123).',
            'expires_in_days': 'Nombre de jours avant péremption.',
        }

class StockMovementForm(forms.ModelForm):
    # Champ texte libre pour saisir le produit (création auto si inexistant)
    product_name = forms.CharField(
        label="Nom du produit",
        max_length=100,
        required=True,
        help_text="Saisir le nom du produit (sera créé si inexistant)"
    )

    # Champ texte pour créer un nouveau lot
    new_batch_code = forms.CharField(
        label="Nouveau lot (si inexistant)",
        max_length=50,
        required=False,
        help_text="Saisir un code pour créer un nouveau lot"
    )

    # Poids unitaire au moment du mouvement
    unit_weight_kg = forms.DecimalField(
        label="Poids unitaire (kg)",
        required=False,
        min_value=0,
        decimal_places=2,
        help_text="Précisez le poids du sac pour ce mouvement (ex: 25 ou 50)"
    )

    class Meta:
        model = StockMovement
        fields = ['product_name', 'movement_type', 'quantity', 'note', 'batch', 'new_batch_code', 'unit_weight_kg']
        labels = {
            'movement_type': 'Type de mouvement',
            'quantity': 'Quantité',
            'note': 'Note',
            'batch': 'Lot existant',
        }
        help_texts = {
            'movement_type': 'Choisissez Réception, Vente/Sortie ou Péremption.',
        }

class StockBatchForm(forms.ModelForm):
    class Meta:
        model = StockBatch
        fields = ['product', 'received_at', 'quantity', 'expires_at']
        labels = {
            'product': 'Produit',
            'received_at': 'Date de réception',
            'quantity': 'Quantité reçue',
            'expires_at': 'Date d’expiration',
        }
        help_texts = {
            'expires_at': 'Si vide, la date sera calculée automatiquement.',
        }
