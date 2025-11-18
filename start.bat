@echo off
chcp 1251 > nul
title Script by Reuz

:menu
cls
echo ===============================
echo        ВЫБЕРИТЕ СКРИПТ
echo ===============================
echo.
echo  1 - Запустить бота (main.py)
echo  2 - Запустить парс групп (pars_groups.py)
echo  0 - Выход
echo.
set /p choice="Введите цифру: "

if "%choice%"=="1" goto run_bot
if "%choice%"=="2" goto run_parser
if "%choice%"=="0" goto exit
echo.
echo Неверный выбор! Нажмите любую клавишу для продолжения...
pause > nul
goto menu

:run_bot
echo.
echo Запуск бота...
python main.py
pause
goto menu

:run_parser
echo.
echo Запуск парсера групп...
python pars_groups.py
pause
goto menu

:exit
echo.
echo Выход...
timeout /t 2 > nul
exit