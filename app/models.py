from django.db import models
import os
import random
import string

# Function to generate the path for storing the image
def criminal_image_path(instance, filename):
    # Generate criminal ID if not already set
    if not instance.criminal_ID:
        prefix = "CRIM"
        random_digits = ''.join(random.choices(string.digits, k=5))
        instance.criminal_ID = f"{prefix}{random_digits}"
    
    # Get file extension from the uploaded file
    file_extension = filename.split('.')[-1]
    
    # Return the path like: criminal_images/CRIM12345.jpg (or .png)
    return f"criminal_images/{instance.criminal_ID}.{file_extension}"

class criminal_model(models.Model):
    criminal_ID = models.CharField(max_length=10, unique=True, blank=True)
    criminal_name = models.CharField(max_length=100, null=True)
    phone_number = models.CharField(max_length=15, null=True)
    cases = models.TextField(null=True)
    location = models.CharField(max_length=100, null=True)
    other_details = models.TextField(blank=True, null=True)
    # Use the dynamic path function for the image field
    upload_criminal_face = models.ImageField(upload_to=criminal_image_path, default='no_profile.jpg')
    createDate = models.DateTimeField(auto_now_add=True, null=True)
    
    def save(self, *args, **kwargs):
        # Generate criminal ID if not set
        if not self.criminal_ID:
            prefix = "CRIM"
            random_digits = ''.join(random.choices(string.digits, k=5))
            self.criminal_ID = f"{prefix}{random_digits}"
            
            # Check for uniqueness
            while criminal_model.objects.filter(criminal_ID=self.criminal_ID).exists():
                random_digits = ''.join(random.choices(string.digits, k=5))
                self.criminal_ID = f"{prefix}{random_digits}"
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.criminal_ID} - {self.criminal_name}"
    
    class Meta:
        db_table = 'criminal_model'
