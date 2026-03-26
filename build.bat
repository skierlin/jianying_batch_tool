@echo off
chcp 65001 >nul 2>&1
title JianyingBatchTool Builder
echo.
echo  ==========================================
echo    JianyingBatchTool - Build Script
echo  ==========================================
echo.

REM ===== Check Python =====
echo [1/4] Checking Python ...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  [ERROR] Python not found!
    echo  Please install Python 3.8+ from https://www.python.org/downloads/
    echo  Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)
python --version
echo.

REM ===== Install deps =====
echo [2/4] Installing dependencies ...
pip install pyJianYingDraft PyQt5 pyinstaller pymediainfo imageio
echo.

REM ===== Build =====
echo [3/4] Building exe (this may take 1-3 minutes) ...
echo.

pyinstaller --noconfirm --onefile --windowed --name JianyingBatchTool --hidden-import pyJianYingDraft --hidden-import pyJianYingDraft.draft_folder --hidden-import pyJianYingDraft.script_file --hidden-import pyJianYingDraft.local_materials --hidden-import pyJianYingDraft.template_mode --hidden-import pyJianYingDraft.jianying_controller --hidden-import pyJianYingDraft.video_segment --hidden-import pyJianYingDraft.audio_segment --hidden-import pyJianYingDraft.text_segment --hidden-import pyJianYingDraft.track --hidden-import pyJianYingDraft.time_util --hidden-import pyJianYingDraft.util --hidden-import pyJianYingDraft.segment --hidden-import pyJianYingDraft.keyframe --hidden-import pyJianYingDraft.animation --hidden-import pyJianYingDraft.exceptions --hidden-import pyJianYingDraft.metadata --hidden-import pyJianYingDraft.metadata.filter_meta --hidden-import pyJianYingDraft.metadata.transition_meta --hidden-import pyJianYingDraft.metadata.video_intro --hidden-import pyJianYingDraft.metadata.video_outro --hidden-import pyJianYingDraft.metadata.video_scene_effect --hidden-import pyJianYingDraft.metadata.video_character_effect --hidden-import pyJianYingDraft.metadata.audio_scene_effect --hidden-import pyJianYingDraft.metadata.text_intro --hidden-import pyJianYingDraft.metadata.text_outro --hidden-import pyJianYingDraft.metadata.text_loop_anim --hidden-import pyJianYingDraft.metadata.group_animation --hidden-import pyJianYingDraft.metadata.font --hidden-import pyJianYingDraft.effect_segment --hidden-import pyJianYingDraft.assets --collect-all pyJianYingDraft --collect-all pymediainfo --collect-all imageio --collect-all comtypes --collect-all uiautomation app.py

if errorlevel 1 (
    echo.
    echo  [ERROR] Build failed! Check the error messages above.
    echo.
    pause
    exit /b 1
)

echo.
echo [4/4] Done!
echo.
echo  ==========================================
echo    Output: dist\JianyingBatchTool.exe
echo  ==========================================
echo.

explorer dist
pause
