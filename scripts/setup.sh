# Create necessary directories
mkdir -p backend/tests
mkdir -p frontend/src/components/Chat
mkdir -p frontend/src/services
mkdir -p frontend/src/types
mkdir -p nginx
mkdir -p logs

# Set permissions
chmod +x scripts/*.sh 2>/dev/null || true

# Create empty __init__.py files for Python packages
touch backend/app/__init__.py
touch backend/app/api/__init__.py
touch backend/app/api/endpoints/__init__.py
touch backend/app/core/__init__.py
touch backend/app/models/__init__.py
touch backend/app/services/__init__.py
touch backend/app/schemas/__init__.py
touch backend/tests/__init__.py

echo "Setup complete!"
