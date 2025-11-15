#!/usr/bin/env python3
"""Simple thermal printer script for task timer cards.

Usage:
    python print_task_timer.py "Task text" minutes

Example:
    python print_task_timer.py "Posprzątać cały\npokój" 10
"""

import sys
import os
import tempfile
import subprocess
from PIL import Image, ImageDraw, ImageFont


def create_task_timer_image(task_text, minutes):
    """Create centered task timer image for thermal printer.

    Args:
        task_text: Text of the task (can contain \n for line breaks)
        minutes: Number of minutes for the timer

    Returns:
        Path to the generated image file
    """
    # Thermal printer dimensions (72mm width at 203 DPI)
    width = 576  # pixels (72mm at 203 DPI)

    # Colors (thermal printers are black and white)
    bg_color = (255, 255, 255)  # white
    text_color = (0, 0, 0)  # black

    # Try to use a bold font for better visibility
    try:
        # Try to find a bold font on the system
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf",  # Windows
            "/System/Library/Fonts/Helvetica.ttc",  # macOS
        ]

        font_path = None
        for path in font_paths:
            if os.path.exists(path):
                font_path = path
                break

        if font_path:
            task_font = ImageFont.truetype(font_path, 48)  # Large font for task
            minutes_font = ImageFont.truetype(font_path, 40)  # Medium font for minutes
        else:
            # Fallback to default font
            task_font = ImageFont.load_default()
            minutes_font = ImageFont.load_default()
    except Exception:
        # If all else fails, use default font
        task_font = ImageFont.load_default()
        minutes_font = ImageFont.load_default()

    # Create a temporary image to measure text
    temp_img = Image.new('RGB', (width, 100), bg_color)
    temp_draw = ImageDraw.Draw(temp_img)

    # Split task text by lines
    task_lines = task_text.replace('\\n', '\n').split('\n')

    # Measure task lines
    task_heights = []
    max_task_width = 0
    for line in task_lines:
        bbox = temp_draw.textbbox((0, 0), line.strip().upper(), font=task_font)
        line_width = bbox[2] - bbox[0]
        line_height = bbox[3] - bbox[1]
        task_heights.append(line_height)
        max_task_width = max(max_task_width, line_width)

    # Measure minutes text
    minutes_text = f"{minutes} MINUT"
    if minutes == 1:
        minutes_text = "1 MINUTA"
    elif minutes in [2, 3, 4]:
        minutes_text = f"{minutes} MINUTY"

    minutes_bbox = temp_draw.textbbox((0, 0), minutes_text, font=minutes_font)
    minutes_width = minutes_bbox[2] - minutes_bbox[0]
    minutes_height = minutes_bbox[3] - minutes_bbox[1]

    # Calculate total height needed
    separator_height = 40  # space between task and minutes
    top_padding = 60
    bottom_padding = 60
    line_spacing = 15

    total_task_height = sum(task_heights) + (len(task_lines) - 1) * line_spacing
    total_height = top_padding + total_task_height + separator_height + minutes_height + bottom_padding

    # Create the final image
    img = Image.new('RGB', (width, total_height), bg_color)
    draw = ImageDraw.Draw(img)

    # Draw border lines at top and bottom
    border_margin = 20
    draw.line([(border_margin, 20), (width - border_margin, 20)], fill=text_color, width=2)
    draw.line([(border_margin, total_height - 20), (width - border_margin, total_height - 20)], fill=text_color, width=2)

    # Draw task text (centered, each line)
    current_y = top_padding
    for i, line in enumerate(task_lines):
        line = line.strip().upper()
        bbox = draw.textbbox((0, 0), line, font=task_font)
        line_width = bbox[2] - bbox[0]
        x = (width - line_width) // 2
        draw.text((x, current_y), line, fill=text_color, font=task_font)
        current_y += task_heights[i] + line_spacing

    # Draw minutes text (centered)
    minutes_x = (width - minutes_width) // 2
    minutes_y = current_y + separator_height - line_spacing
    draw.text((minutes_x, minutes_y), minutes_text, fill=text_color, font=minutes_font)

    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
    img.save(temp_file.name, 'PNG')
    temp_file.close()

    return temp_file.name


def print_with_cups(image_path, printer_name=None):
    """Print image using CUPS.

    Args:
        image_path: Path to the image file to print
        printer_name: Name of the CUPS printer (None for default)
    """
    try:
        cmd = ['lp']

        if printer_name:
            cmd.extend(['-d', printer_name])

        # Options for better quality on thermal printer
        cmd.extend([
            '-o', 'fit-to-page',
            '-o', 'media=Custom.72x200mm',  # 72mm width (adjust length as needed)
            image_path
        ])

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✅ Wydruk wysłany do drukarki!")
        if result.stdout:
            print(f"   {result.stdout.strip()}")
        return True

    except subprocess.CalledProcessError as e:
        print(f"❌ Błąd drukowania CUPS: {e}")
        if e.stderr:
            print(f"   {e.stderr}")
        return False
    except FileNotFoundError:
        print("❌ CUPS (lp) nie jest zainstalowany lub niedostępny")
        print("   Zainstaluj CUPS: sudo apt-get install cups")
        return False


def main():
    """Main entry point."""
    if len(sys.argv) != 3:
        print("Użycie: python print_task_timer.py \"Tekst zadania\" minuty")
        print()
        print("Przykład:")
        print('  python print_task_timer.py "Posprzątać cały\\npokój" 10')
        print()
        print("Uwaga: Użyj \\n w tekście zadania aby podzielić na linie")
        sys.exit(1)

    task_text = sys.argv[1]

    try:
        minutes = int(sys.argv[2])
        if minutes <= 0:
            raise ValueError("Minuty muszą być liczbą dodatnią")
    except ValueError as e:
        print(f"❌ Błąd: {e}")
        print("Minuty muszą być liczbą całkowitą większą od 0")
        sys.exit(1)

    print("=" * 50)
    print("DRUKARKA ZADAŃ Z TIMEREM")
    print("=" * 50)
    print()
    print(f"Zadanie: {task_text.replace(chr(92) + 'n', ' / ')}")
    print(f"Czas: {minutes} minut")
    print()

    # Create image
    print("🖼️  Tworzenie obrazu...")
    try:
        image_path = create_task_timer_image(task_text, minutes)
        print(f"   Obraz zapisany: {image_path}")
    except Exception as e:
        print(f"❌ Błąd tworzenia obrazu: {e}")
        sys.exit(1)

    # Print image
    print()
    print("🖨️  Wysyłanie do drukarki CUPS...")
    success = print_with_cups(image_path)

    # Cleanup
    try:
        os.unlink(image_path)
    except Exception:
        pass

    print()
    print("=" * 50)
    if success:
        print("✅ Gotowe!")
    else:
        print("⚠️  Drukowanie nie powiodło się")
        print(f"   Obraz został zapisany w: {image_path}")
    print("=" * 50)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
