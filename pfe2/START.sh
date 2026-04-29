#!/bin/bash

# Script de démarrage de l'application EduShare pour Linux/Mac

cd "$(dirname "$0")/back-end"

echo ""
echo "========================================"
echo "  EduShare - Knowledge Sharing Platform"
echo "========================================"
echo ""

# Vérifier les dépendances
echo "[1/3] Vérification de la configuration..."
python3 check_setup.py
if [ $? -ne 0 ]; then
    echo ""
    echo "Erreur: Configuration incomplète"
    echo "Installez les dépendances: pip install -r requirements.txt"
    exit 1
fi

echo ""
echo "[2/3] Vérification de la base de données..."
if [ ! -f "database.db" ]; then
    echo "Base de données non trouvée. Initialisation..."
    python3 init_db.py
    if [ $? -ne 0 ]; then
        echo "Erreur lors de l'initialisation de la base de données"
        exit 1
    fi
else
    echo "Base de données existante détectée."
fi

echo ""
echo "[3/3] Lancement de l'application..."
echo ""
echo "L'application sera accessible à: http://localhost:5000"
echo ""
echo "Compte administrateur par défaut:"
echo "   Email: admin@edushare.com"
echo "   Mot de passe: admin123"
echo ""
echo "Appuyez sur Ctrl+C pour arrêter le serveur"
echo ""

python3 app.py
