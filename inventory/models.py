from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError

UNIT_CHOICES = [
    ('KG', 'Kilogrammes'),
    ('SAC_25', 'Sac 25 kg'),
    ('SAC_50', 'Sac 50 kg'),
]

PRODUCT_TYPES = [
    ('MAIS', 'Maïs'),
    ('FARINE', 'Farine'),
]

MOVEMENT_TYPES = [
    ('IN', 'Réception'),
    ('OUT', 'Vente/Sortie'),
    ('EXP', 'Péremption'),
]

class Product(models.Model):
    name = models.CharField("Nom du produit", max_length=100)
    product_type = models.CharField("Type de produit", max_length=10, choices=PRODUCT_TYPES)
    unit = models.CharField("Unité", max_length=10, choices=UNIT_CHOICES)
    unit_weight_kg = models.DecimalField("Poids unitaire (kg)", max_digits=10, decimal_places=2, default=0)
    sku = models.CharField("Code SKU", max_length=50, unique=True)
    min_stock = models.PositiveIntegerField("Stock minimum", default=0)
    is_perishable = models.BooleanField("Est périssable", default=True)
    expires_in_days = models.PositiveIntegerField("Durée de conservation (jours)", default=365)

    def __str__(self):
        return f"{self.name} ({self.get_unit_display()})"

    @property
    def current_stock(self):
        in_qty = self.movements.filter(movement_type='IN').aggregate(models.Sum('quantity'))['quantity__sum'] or 0
        out_qty = self.movements.filter(movement_type='OUT').aggregate(models.Sum('quantity'))['quantity__sum'] or 0
        exp_qty = self.movements.filter(movement_type='EXP').aggregate(models.Sum('quantity'))['quantity__sum'] or 0
        return (in_qty or 0) - (out_qty or 0) - (exp_qty or 0)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Crée automatiquement un lot si produit périssable et aucun lot existant
        if self.is_perishable and not self.batches.exists():
            StockBatch.objects.create(
                product=self,
                received_at=timezone.now().date(),
                quantity=0
            )

class StockBatch(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='batches')
    received_at = models.DateField("Date de réception", default=timezone.now)
    quantity = models.PositiveIntegerField("Quantité")
    expires_at = models.DateField("Date d’expiration", null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.product.is_perishable and not self.expires_at:
            self.expires_at = self.received_at + timezone.timedelta(days=self.product.expires_in_days)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Lot {self.product.sku} du {self.received_at} ({self.quantity})"

class StockMovement(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='movements')
    movement_type = models.CharField("Type de mouvement", max_length=3, choices=MOVEMENT_TYPES)
    quantity = models.PositiveIntegerField("Quantité")
    created_at = models.DateTimeField("Date de création", auto_now_add=True)
    note = models.CharField("Note", max_length=200, blank=True)
    batch = models.ForeignKey(StockBatch, on_delete=models.SET_NULL, null=True, blank=True)
    unit_weight_kg = models.DecimalField("Poids unitaire (kg)", max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.product.sku} x{self.quantity}"

    def clean(self):
        # ✅ Correction : ne pas valider si aucun produit n’est encore associé
        if not self.product_id:
            return

        if self.movement_type in ['OUT', 'EXP']:
            current = self.product.current_stock
            if self.quantity > current:
                raise ValidationError("La quantité demandée est supérieure au stock disponible.")

    def save(self, *args, **kwargs):
        # Crée automatiquement un lot si non fourni
        if not self.batch_id:
            batch = StockBatch.objects.create(
                product=self.product,
                received_at=timezone.now().date(),
                quantity=self.quantity
            )
            self.batch = batch

        super().save(*args, **kwargs)

        # Mettre à jour le produit avec le poids unitaire si renseigné
        if self.unit_weight_kg is not None and self.product.unit_weight_kg != self.unit_weight_kg:
            self.product.unit_weight_kg = self.unit_weight_kg
            self.product.save(update_fields=["unit_weight_kg"])

class Alert(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='alerts')
    message = models.CharField("Message", max_length=200)
    created_at = models.DateTimeField("Date de création", auto_now_add=True)
    resolved = models.BooleanField("Résolue", default=False)

    def __str__(self):
        return f"Alerte: {self.product.sku} - {self.message}"
