"""
Generate PNG icons from existing favicon for PWA
Run: python generate_icons.py
"""
import os
from PIL import Image

try:
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    img_dir = os.path.join(script_dir, 'static', 'img')
    
    # Look for existing favicon (check multiple possible names)
    favicon_names = ['favicon.png']
    source_favicon = None
    
    for name in favicon_names:
        path = os.path.join(img_dir, name)
        if os.path.exists(path):
            source_favicon = path
            print(f'Found existing favicon: {name}')
            break
    
    if not source_favicon:
        print('❌ No existing favicon found!')
        print('Please place your favicon.png in GUI/static/img/')
        exit(1)
    
    # Open the source favicon
    favicon = Image.open(source_favicon)
    
    # Convert to RGBA if needed (to handle transparency)
    if favicon.mode != 'RGBA':
        favicon = favicon.convert('RGBA')
    
    # Create PNG icons in different sizes
    sizes = {
        'icon-192.png': 192,
        'icon-512.png': 512
    }
    
    for filename, size in sizes.items():
        output_path = os.path.join(img_dir, filename)
        
        # Resize with high-quality resampling
        resized = favicon.resize((size, size), Image.Resampling.LANCZOS)
        
        # Save as PNG
        resized.save(output_path, 'PNG')
        print(f'✓ Generated {filename} ({size}x{size})')
    
    print('\n✅ All icons generated from your favicon!')
    print('Your PWA is ready to be installed on devices.')
    
except ImportError as e:
    print(f'❌ Error: Missing package - {e}')
    print('Please run: pip install pillow')
except Exception as e:
    print(f'❌ Error: {e}')
    import traceback
    traceback.print_exc()
