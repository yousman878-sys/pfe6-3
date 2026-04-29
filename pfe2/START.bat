@echo off
REM Script de démarrage de l'application EduShare

cd /d "%~dp0\back-end"

echo.
echo ========================================
echo  EduShare - Knowledge Sharing Platform
echo ========================================
echo.

REM Vérifier les dépendances
echo [1/3] Vérification de la configuration...
python check_setup.py
if errorlevel 1 (
    echo.
    echo Erreur: Configuration incomplète
    echo Installez les dépendances: pip install -r requirements.txt
    pause
    exit /b 1
)

echo.
echo [2/3] Vérification de la base de données...
if not exist "database.db" (
    echo Base de données non trouvée. Initialisation...
    python init_db.py
    if errorlevel 1 (
        echo Erreur lors de l'initialisation de la base de données
        pause
        exit /b 1
    )
) else (
    echo Base de données existante détectée.
)

echo.
echo [3/3] Lancement de l'application...
echo.
echo L'application sera accessible à: http://localhost:5000
echo.
echo Compte administrateur par défaut:
echo   Email: admin@edushare.com
echo   Mot de passe: admin123
echo.
echo Appuyez sur Ctrl+C pour arrêter le serveur
echo.

python app.py

pause
