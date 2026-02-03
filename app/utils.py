import cv2
import os
import numpy as np


def compare_with_folder(uploaded_image_path, folder_path, threshold=70):
    # Load the uploaded image and convert it to grayscale
    uploaded_image = cv2.imread(uploaded_image_path, cv2.IMREAD_GRAYSCALE)
    if uploaded_image is None:
        print("Error loading uploaded image.")
        return []

    # Initialize LBPH recognizer
    recognizer = cv2.face.LBPHFaceRecognizer_create()

    # List to store matched images
    matched_images = []

    # Loop through all images in the folder and compare them
    for filename in os.listdir(folder_path):
        image_path = os.path.join(folder_path, filename)
        folder_image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if folder_image is None:
            continue  # Skip if the image couldn't be loaded

        # Train the recognizer with the folder image (using an arbitrary label 0)
        recognizer.train([folder_image], np.array([0]))

        # Predict using the uploaded image
        label, confidence = recognizer.predict(uploaded_image)

        # If the confidence is below the threshold, consider it a match
        if confidence < threshold:
            matched_images.append((filename, confidence))

    # Sort matched images by confidence (lower confidence is better)
    matched_images.sort(key=lambda x: x[1])  # Sort by confidence

    print('-------------------', matched_images)

    return matched_images
