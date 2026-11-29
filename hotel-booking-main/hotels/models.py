from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
import uuid

# Old AI-generated placeholder that some saved rooms still point to.
LEGACY_PLACEHOLDER_IMAGE = "/static/images/hero-hotel.png"
# Real hotel room photos (see static/images/CREDITS.md).
REAL_ROOM_IMAGES = [
    "/static/images/kigali-hotel-suite.jpg",
    "/static/images/kigali-hotel-room-classic.jpg",
    "/static/images/kigali-hotel-room-modern.jpg",
]
# A different photo for each demo room, chosen to match its room/bed type.
# Keyed by room identifier so it is the same in every database.
ROOM_PHOTOS = {
    "KIG-SUI-01": "/static/images/kigali-hotel-suite.jpg",         # Garden Suite
    "TR5-DLX-01": "/static/images/kigali-hotel-room-classic.jpg",  # Deluxe Hill View Double
    "KGL-LKV-01": "/static/images/kigali-hotel-room-modern.jpg",   # Kivu Skyline Deluxe
    "TR5-STD-01": "/static/images/room-single.jpg",                # Standard Single Room
    "TR5-TWN-01": "/static/images/room-twin.jpg",                  # Comfort Twin Room
    "TR5-FAM-01": "/static/images/room-family.jpg",                # Family Valley Room
    "TR5-STE-01": "/static/images/room-suite-view.jpg",            # Executive Hill Suite
    "KGL-KNG-01": "/static/images/room-king.jpg",                  # Superior City King
    "KGL-DBL-01": "/static/images/room-classic-double.jpg",        # Classic Double Kigali
    "INZ-STE-01": "/static/images/room-suite-lounge.jpg",          # Garden Terrace Suite
    "INZ-STD-01": "/static/images/room-studio-kitchenette.jpg",    # Cozy Studio Double
    "TR5-CAN-01": "/static/images/room-canopy-king.jpg",           # Ruyenzi Canopy King
}

def generate_room_identifier():
    return "RM-" + uuid.uuid4().hex[:8].upper()

class Amenity(models.Model):
    name = models.CharField(max_length=80, unique=True)
    icon = models.CharField(max_length=40, default="bi-check2-circle")
    def __str__(self): return self.name
    class Meta: verbose_name_plural = "amenities"; ordering = ["name"]

class Hotel(models.Model):
    name = models.CharField(max_length=160)
    city = models.CharField(max_length=100, db_index=True)
    country = models.CharField(max_length=100)
    description = models.TextField()
    address = models.CharField(max_length=255)
    rating = models.DecimalField(max_digits=2, decimal_places=1, validators=[MinValueValidator(0), MaxValueValidator(5)])
    image_url = models.URLField(blank=True)
    featured = models.BooleanField(default=False)
    amenities = models.ManyToManyField(Amenity, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name
    class Meta: ordering = ["-featured", "-rating", "name"]

class Room(models.Model):
    ROOM_TYPES = [("standard", "Standard"), ("deluxe", "Deluxe"), ("suite", "Suite"), ("family", "Family")]
    BED_TYPES = [
        ("single", "Single Bed"),
        ("double", "Double Bed"),
        ("queen", "Queen Bed"),
        ("king", "King Bed"),
        ("twin", "Twin Beds"),
    ]
    VIEW_TYPES = [
        ("garden", "Garden View"),
        ("hill", "Hill / Mountain View"),
        ("city", "City View"),
        ("courtyard", "Courtyard View"),
    ]
    STATUS_CHOICES = [("available", "Available"), ("maintenance", "Maintenance"), ("inactive", "Inactive")]

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name="rooms")
    identifier = models.CharField(max_length=40, unique=True, default=generate_room_identifier, help_text="Unique room number or inventory code")
    name = models.CharField(max_length=120)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES)
    bed_type = models.CharField(max_length=20, choices=BED_TYPES, default="double")
    view_type = models.CharField(max_length=20, choices=VIEW_TYPES, default="garden")
    has_breakfast = models.BooleanField(default=True, verbose_name="Breakfast included")
    has_ac = models.BooleanField(default=True, verbose_name="Air conditioning")
    is_quiet = models.BooleanField(default=True, verbose_name="Quiet room / low noise")
    description = models.TextField()
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    capacity = models.PositiveSmallIntegerField(default=2, validators=[MinValueValidator(1)])
    image = models.ImageField(upload_to="rooms/%Y/%m/", blank=True)
    image_url = models.URLField(blank=True)
    amenities = models.ManyToManyField(Amenity, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="available", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def active(self): return self.status == "available"
    @property
    def display_image(self):
        if self.image:
            return self.image.url
        # Rooms still saved with the old AI-generated placeholder get a real photo
        # instead: their own one if listed, otherwise one picked by room id.
        if self.image_url == LEGACY_PLACEHOLDER_IMAGE:
            return ROOM_PHOTOS.get(self.identifier) or REAL_ROOM_IMAGES[(self.pk or 0) % len(REAL_ROOM_IMAGES)]
        return self.image_url
    def __str__(self): return f"{self.hotel.name} · {self.name}"
    class Meta:
        ordering = ["price_per_night", "name"]
        constraints = [models.UniqueConstraint(fields=["hotel", "identifier"], name="unique_hotel_room_identifier")]
