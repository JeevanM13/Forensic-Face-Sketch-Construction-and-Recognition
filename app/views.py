from django.shortcuts import render, redirect, get_object_or_404
import sys
from django.conf import settings
import os
import sys
import os
import threading
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
                             QPushButton, QScrollArea, QGridLayout, QRadioButton,
                             QFileDialog)
from PyQt5.QtGui import QPixmap, QPainter, QIcon, QCursor
from PyQt5.QtCore import Qt, QPoint, QPointF, QSize, QRectF 
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.contrib.auth.models import User
from .models import *
import threading
from django.core.paginator import Paginator
from .utils import *




# Create your views here.


class SketchApp(QWidget):
    def __init__(self):
        super().__init__()
        self.elements_path = os.path.join(settings.BASE_DIR, 'static')
        self.facial_parts = {
            "head": QPixmap(os.path.join(self.elements_path, "head", "01.png")),
        }
        self.parts_on_canvas = []
        self.current_selected_part_index = -1
        self.mode = "add"
        self.dragging = False
        self.drag_offset = QPoint()
        self.initUI()

    def initUI(self):
        self.setGeometry(100, 100, 1200, 800)
        self.setWindowTitle('Forensic Face Sketch')

        self.canvas = QLabel(self)
        self.canvas.setStyleSheet("background-color: white; border: 1px solid black;")
        self.canvas.setFixedSize(800, 800)
        self.canvas.setMouseTracking(True) # Enable mouse tracking for events

        self.category_layout = QVBoxLayout()
        self.create_category_buttons()

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area_content = QWidget()
        self.image_display_layout = QGridLayout(self.scroll_area_content)
        self.image_display_layout.setSpacing(10)
        self.scroll_area.setWidget(self.scroll_area_content)

        self.save_btn = QPushButton("Save Sketch")
        self.save_btn.clicked.connect(self.save_sketch)

        self.mode_add_btn = QRadioButton("Add Mode")
        self.mode_erase_btn = QRadioButton("Erase Mode")
        self.mode_add_btn.setChecked(True)

        self.mode_add_btn.toggled.connect(self.set_mode)
        self.mode_erase_btn.toggled.connect(self.set_mode)

        mode_layout = QHBoxLayout()
        mode_layout.addWidget(self.mode_add_btn)
        mode_layout.addWidget(self.mode_erase_btn)

        control_panel_layout = QVBoxLayout()
        control_panel_layout.addLayout(self.category_layout)
        control_panel_layout.addWidget(self.scroll_area)
        control_panel_layout.addLayout(mode_layout)
        control_panel_layout.addWidget(self.save_btn)

        main_layout = QHBoxLayout()
        main_layout.addWidget(self.canvas)
        main_layout.addLayout(control_panel_layout)
        self.setLayout(main_layout)

        self.setFocusPolicy(Qt.StrongFocus)
        self.update_canvas()

    def set_mode(self):
        if self.mode_add_btn.isChecked():
            self.mode = "add"
            self.setCursor(Qt.ArrowCursor)
        else:
            self.mode = "erase"
            self.setCursor(QCursor(Qt.PointingHandCursor))

    def create_category_buttons(self):
        categories = ["eyebrows", "eyes", "hair", "head", "lips", "more", "mustach", "nose"]
        grid_layout = QGridLayout()
        row, col = 0, 0

        for category in categories:
            btn = QPushButton(category.capitalize())
            btn.clicked.connect(lambda _, c=category: self.show_images(c))
            grid_layout.addWidget(btn, row, col)

            col += 1
            if col > 3:
                col = 0
                row += 1

        self.category_layout.addLayout(grid_layout)

    def show_images(self, category):
        for i in reversed(range(self.image_display_layout.count())):
            widget = self.image_display_layout.itemAt(i).widget()
            widget.setParent(None)

        category_path = os.path.join(self.elements_path, category)
        if not os.path.isdir(category_path):
            return

        images = [f for f in os.listdir(category_path) if f.endswith(('.png', '.jpg'))]
        row, col = 0, 0
        for image_name in images:
            image_path = os.path.join(category_path, image_name)
            pixmap = QPixmap(image_path).scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            btn = QPushButton()
            btn.setIcon(QIcon(pixmap))
            btn.setIconSize(QSize(100, 100))
            btn.setFixedSize(120, 120)
            btn.setStyleSheet("border: 1px solid gray;")
            btn.clicked.connect(lambda _, path=image_path, cat=category: self.add_part(cat, path))
            self.image_display_layout.addWidget(btn, row, col)

            col += 1
            if col > 2:
                col = 0
                row += 1

    def add_part(self, part_type, image_path=None):
        if part_type == "head" and any(p.get('type') == 'head' for p in self.parts_on_canvas):
            return

        pixmap_to_add = QPixmap(image_path).scaledToWidth(300) if image_path else self.facial_parts["head"].scaledToWidth(400)

        self.parts_on_canvas.append({
            "type": part_type,
            "pixmap": pixmap_to_add,
            "original_pixmap": QPixmap(image_path) if image_path else self.facial_parts["head"],
            "pos": QPoint(400 - pixmap_to_add.width() // 2, 400 - pixmap_to_add.height() // 2),
            "scale_factor": 1.0,
            "rotation": 0
        })
        self.current_selected_part_index = len(self.parts_on_canvas) - 1
        self.update_canvas()

    def update_canvas(self):
        temp_pixmap = QPixmap(self.canvas.size())
        temp_pixmap.fill(Qt.white)

        painter = QPainter(temp_pixmap)

        # Sort parts so the head is drawn first (at the bottom)
        sorted_parts = sorted(self.parts_on_canvas, key=lambda p: 0 if p.get('type') == 'head' else 1)
        original_indices = {id(p): i for i, p in enumerate(self.parts_on_canvas)}

        for part in sorted_parts:
            # Save the current state of the painter
            painter.save()

            # Translate to the center of the pixmap
            center = QPointF(part["pos"].x() + part["pixmap"].width() / 2, part["pos"].y() + part["pixmap"].height() / 2)
            painter.translate(center)

            # Rotate the painter
            painter.rotate(part["rotation"])

            # Draw the pixmap, translating back
            painter.translate(-center)
            painter.drawPixmap(part["pos"], part["pixmap"])

            # Restore the painter state to remove transformations for subsequent drawings
            painter.restore()

            # Draw a selection border if this is the selected part
            if original_indices[id(part)] == self.current_selected_part_index:
                painter.setPen(Qt.red)
                painter.drawRect(part["pos"].x(), part["pos"].y(), part["pixmap"].width(), part["pixmap"].height())

        painter.end()
        self.canvas.setPixmap(temp_pixmap)

    def save_sketch(self):
        final_pixmap = QPixmap(self.canvas.size())
        final_pixmap.fill(Qt.white)
        painter = QPainter(final_pixmap)
        sorted_parts = sorted(self.parts_on_canvas, key=lambda p: 0 if p.get('type') == 'head' else 1)
        for part in sorted_parts:
            painter.drawPixmap(part["pos"], part["pixmap"])
        painter.end()

        file_path, _ = QFileDialog.getSaveFileName(self, "Save Sketch", "", "PNG Files (*.png);;JPEG Files (*.jpg)")
        if file_path:
            final_pixmap.save(file_path)

    # --- New Event Handlers for Interaction ---
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
            clicked_point = event.pos() - self.canvas.pos()
            
            # Find which part was clicked (from top to bottom)
            sorted_parts = sorted(self.parts_on_canvas, key=lambda p: 0 if p.get('type') == 'head' else 1, reverse=True)
            for part in sorted_parts:
                part_rect = QRectF(part["pos"].x(), part["pos"].y(), part["pixmap"].width(), part["pixmap"].height())
                if part_rect.contains(clicked_point):
                    original_index = self.parts_on_canvas.index(part)
                    self.current_selected_part_index = original_index

                    if self.mode == "erase":
                        del self.parts_on_canvas[self.current_selected_part_index]
                        self.current_selected_part_index = -1
                        self.update_canvas()
                        return
                    else:
                        self.dragging = True
                        self.drag_offset = clicked_point - part["pos"]
                        self.update_canvas()
                        return
            
            # If nothing was clicked, deselect any part
            self.current_selected_part_index = -1
            self.update_canvas()

    def mouseMoveEvent(self, event):
        if self.dragging and self.current_selected_part_index != -1 and self.mode == "add":
            new_pos = event.pos() - self.canvas.pos() - self.drag_offset
            self.parts_on_canvas[self.current_selected_part_index]["pos"] = new_pos
            self.update_canvas()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
    
    def wheelEvent(self, event):
        if self.current_selected_part_index != -1 and self.mode == "add":
            part = self.parts_on_canvas[self.current_selected_part_index]
            scale_change = 0.1
            if event.angleDelta().y() > 0:
                part["scale_factor"] += scale_change
            else:
                part["scale_factor"] -= scale_change
            
            # Re-scale the pixmap while maintaining aspect ratio
            new_width = int(part["original_pixmap"].width() * part["scale_factor"])
            part["pixmap"] = part["original_pixmap"].scaledToWidth(new_width, Qt.SmoothTransformation)
            
            self.update_canvas()

    def keyPressEvent(self, event):
        if self.current_selected_part_index != -1 and self.mode == "add":
            part = self.parts_on_canvas[self.current_selected_part_index]
            
            if event.key() == Qt.Key_Right:
                part["rotation"] += 5
            elif event.key() == Qt.Key_Left:
                part["rotation"] -= 5
            
            self.update_canvas()

        if event.key() == Qt.Key_Q:
            print("Q key pressed. Closing window...")
            self.close()

# Main function to run the application
def run_sketch_app():
    app = QApplication(sys.argv)
    ex = SketchApp()
    ex.show()
    sys.exit(app.exec_())


def sketch_view(request):
    sketch_thread = threading.Thread(target=run_sketch_app)
    sketch_thread.start()

    return redirect('dashboard')

def user_registration(request):
    if request.method == "POST":
        firstName = request.POST.get('firstName')
        lastName = request.POST.get('lastName')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirmPassword = request.POST.get('confirmPassword')
        
        if password != confirmPassword:
            messages.error(request, 'Passwords do not match.')
            return redirect('user_registration')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return redirect('user_registration')
        
        User.objects.create_user(
            username=username,
            first_name = firstName,
            last_name = lastName, 
            email=email,
            password=password
        )
        messages.success(request, 'user registered successfully')
        return redirect('user_login')
    
    return render(request, 'registration.html')

def user_login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, email=email, password=password)
        if user:
            login(request, user)
            request.session['login'] = 'user'
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid login credentials')
            return redirect('user_login')
    return render(request, 'user_login.html')

def logout_user(request):
    logout(request)
    request.session.flush()
    return redirect('index')

def dashboard(request):
    login = request.session.get('login')
    return render(request, 'dashboard.html', {'login':login})

def admin_login(request):
    if request.method == 'POST':
        manager = request.POST.get('name')
        password = request.POST.get('password')
        user = authenticate(request, username=manager, password=password)

        if user is not None:
            if user.is_superuser:
                request.session['login'] = 'admin'
                login(request, user)
                return redirect('dashboard')
    return render(request, 'admin_login.html')

@login_required(login_url='user_login')
def recognize_face(request):
    login = request.session.get('login')
    matched_faces = []
    if request.method == 'POST':
        upload_image = request.FILES.get('upload_image')
        print('GRRRRRRRRRRR', upload_image)

        if upload_image:
            # Save the uploaded image temporarily to compare
            image_path = os.path.join(settings.MEDIA_ROOT, 'temp_uploaded_image.jpg')
            with open(image_path, 'wb') as f:
                for chunk in upload_image.chunks():
                    f.write(chunk)

            # Step 2: Compare the uploaded image with the criminal images
            folder_path = os.path.join(settings.MEDIA_ROOT, 'criminal_Images')  # Path to your criminal image folder
            print('rrrrrrrrrrr', folder_path)
            matched_images = compare_with_folder(image_path, folder_path)

            for match_image, confidence in matched_images:
                print(match_image)
                criminal_id = match_image.split('.')[0]
                print(criminal_id)

                # Search for criminal details based on the matched image name
                criminal = criminal_model.objects.filter(criminal_ID=criminal_id).first()
                print(criminal)
                if criminal:
                    matched_faces.append({
                        'image_url': criminal.upload_criminal_face.url,
                        'name': criminal.criminal_name,
                        'id': criminal.criminal_ID,
                        'score': round((1 - confidence / 100) * 100, 2),  # Convert confidence to percentage
                        'date': criminal.createDate,
                    })

        return render(request, 'recognize_face.html', {
        'login': login,
        'matched_faces': matched_faces
        })
    return render(request, 'recognize_face.html', {'login':login})

@login_required(login_url='admin_login')
def add_criminal(request):
    if request.method == "POST":
        name = request.POST.get('name')
        phone_number = request.POST.get('phone_number')
        cases = request.POST.get('cases')
        location = request.POST.get('location')
        other_details = request.POST.get('other_details')
        criminal_face = request.FILES.get('criminal_face')  

        # The criminal_ID and filename will be auto-generated in the model's save method
        criminal = criminal_model(
            criminal_name=name,
            phone_number=phone_number,
            cases=cases,
            location=location,
            other_details=other_details,
            upload_criminal_face=criminal_face,
        )
        criminal.save()

        messages.success(request, 'criminal added successfully')
        
        return redirect('add_criminal')  # Add appropriate redirect
    
    return render(request, 'upload_criminal_details.html')

@login_required(login_url='admin_login')
def view_criminals(request):
    criminals_list = criminal_model.objects.all().order_by('-id')
    
    
    search_query = request.GET.get('search', '')
    if search_query:
        criminals_list = criminals_list.filter(
            Q(criminal_name__icontains=search_query) |
            Q(criminal_ID__icontains=search_query) |
            Q(location__icontains=search_query) |
            Q(cases__icontains=search_query) |
            Q(phone_number__icontains=search_query)
        )
    
    paginator = Paginator(criminals_list, 9)  
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'criminals': page_obj,  
        'page_obj': page_obj,
        'is_paginated': paginator.num_pages > 1,
        'search_query': search_query,  
    }
    
    return render(request, 'view_criminals.html', context)


@login_required(login_url='admin_login')
def delete_criminal(request, id):
    get_criminal = criminal_model.objects.get(id=id)
    get_criminal.delete()
    messages.success(request, 'record will be deleted successfully')
    return redirect('view_criminals')

