import sys
import subprocess
import socket
import webbrowser
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QGridLayout
from PyQt5.QtCore import Qt


def set_bulb_color(bulb, status):
    """Меняет цвет лампочки с 3D-эффектом и равномерной тонкой рамкой (без внешних теней)"""
    if status == "green":
        bulb.setStyleSheet("""
            background-color: qradialgradient(cx:0.35, cy:0.35, radius:0.85, fx:0.35, fy:0.35, 
                                              stop:0 #e8fcf0, stop:0.2 #a3f7bf, stop:0.6 #2ecc71, stop:1 #1e824c);
            border: 1px solid #1e824c;
            border-radius: 12px;
        """)
    elif status == "red":
        bulb.setStyleSheet("""
            background-color: qradialgradient(cx:0.35, cy:0.35, radius:0.85, fx:0.35, fy:0.35, 
                                              stop:0 #fff0f0, stop:0.2 #ffadad, stop:0.6 #e74c3c, stop:1 #962d22);
            border: 1px solid #962d22;
            border-radius: 12px;
        """)
    else:
        # Матово-серый индикатор с равномерной рамкой
        bulb.setStyleSheet("""
            background-color: qradialgradient(cx:0.35, cy:0.35, radius:0.85, fx:0.35, fy:0.35, 
                                              stop:0 #f3f4f6, stop:0.3 #9ca3af, stop:0.7 #4b5563, stop:1 #1f2937);
            border: 1px solid #374151;
            border-radius: 12px;
        """)


def reset_all_bulbs(bulbs_list):
    """Перекрашивает все лампочки обратно в серый цвет"""
    for bulb in bulbs_list:
        set_bulb_color(bulb, "gray")


def run_ping(btn, bulb):
    """Выполняет команду ping (Таймаут 2 секунды) с абсолютным скрытием окна"""
    ip = btn.property("current_ip")
    cmd = ["ping", "-n", "1", "-w", "2000", ip]

    # Флаг CREATE_NO_WINDOW гарантирует, что Windows вообще не выделит консоль для процесса
    CREATE_NO_WINDOW = 0x08000000

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW
        )
        if result.returncode == 0:
            set_bulb_color(bulb, "green")
        else:
            set_bulb_color(bulb, "red")
    except Exception:
        set_bulb_color(bulb, "red")


def run_telnet(btn, bulb):
    """Выполняет проверку доступности порта через сокет с гарантированным закрытием"""
    ip = btn.property("current_ip")
    port = btn.property("current_port")

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2.0)

    try:
        s.connect((ip, int(port)))
        set_bulb_color(bulb, "green")
    except Exception:
        set_bulb_color(bulb, "red")
    finally:
        s.close()


def check_all_servers(action_type, servers_action_list, trigger_button):
    """Проверяет все серверы разом с раздельной блокировкой только нужного типа проверок"""
    # Блокируем массовую кнопку запуска
    trigger_button.setEnabled(False)

    # Блокируем индивидуальные кнопки только выбранного типа проверки (ping или telnet)
    for ping_btn, _, telnet_btn, _ in servers_action_list:
        if action_type == "ping":
            ping_btn.setEnabled(False)
        elif action_type == "telnet":
            telnet_btn.setEnabled(False)

    QApplication.processEvents()  # Принудительно визуально обновляем интерфейс

    # Запускаем цикл проверок
    for ping_btn, ping_bulb, telnet_btn, telnet_bulb in servers_action_list:
        if action_type == "ping":
            run_ping(ping_btn, ping_bulb)
        elif action_type == "telnet":
            run_telnet(telnet_btn, telnet_bulb)
        QApplication.processEvents()

    # Разблокируем массовую кнопку по завершении
    trigger_button.setEnabled(True)

    # Разблокируем индивидуальные кнопки обратно
    for ping_btn, _, telnet_btn, _ in servers_action_list:
        if action_type == "ping":
            ping_btn.setEnabled(True)
        elif action_type == "telnet":
            telnet_btn.setEnabled(True)

    QApplication.processEvents()


def run_tracert(tracert_combo, servers_action_list):
    """Находит актуальный IP выбранного сервера и запускает команду tracert по явному пути"""
    selected_server_name = tracert_combo.currentText()
    target_ip = None

    for ping_btn, _, _, _ in servers_action_list:
        if ping_btn.property("server_name") == selected_server_name:
            target_ip = ping_btn.property("current_ip")
            break

    if target_ip:
        try:
            tracert_path = "C:\\Windows\\System32\\tracert.exe"
            subprocess.Popen(f'start cmd /k "{tracert_path}" {target_ip}', shell=True)
        except Exception as e:
            print(f"Ошибка запуска tracert: {e}")


def open_config_url(mode_selector):
    """Открывает точные гиперссылки конфигурации в зависимости от выбранного режима сети"""
    current_mode = mode_selector.currentText()

    if current_mode == "LAN":
        url = "http://192.168.105.45/pserver/getPersonalData.php"
    else:  # Для режима 3G/4G
        url = "http://10.9.1.8/pserver/getPersonalData.php"

    try:
        webbrowser.open(url)
    except Exception as e:
        print(f"Ошибка открытия браузера: {e}")


def change_network_mode(mode_name, networks_data, servers_action_list, bulbs_list):
    """Срабатывает при переключении режима LAN / 3G/4G"""
    reset_all_bulbs(bulbs_list)
    selected_network = networks_data[mode_name]

    for ping_btn, _, telnet_btn, _ in servers_action_list:
        server_name = ping_btn.property("server_name")
        connection_data = selected_network.get(server_name)
        if connection_data:
            new_ip, new_port = connection_data
            ping_btn.setProperty("current_ip", new_ip)
            telnet_btn.setProperty("current_ip", new_ip)
            telnet_btn.setProperty("current_port", new_port)


def create_server_widget(server_name, initial_ip, initial_port, bulbs_list, servers_action_list):
    """Создает визуальный блок для одного сервера с названиями цвета RGB 0,112,192"""
    container = QWidget()
    container.setStyleSheet("""
        QWidget {
            background-color: #f8fafc; 
            border: 1px solid #cbd5e1; 
            border-radius: 8px;
        }
    """)

    layout = QVBoxLayout(container)
    layout.setContentsMargins(15, 12, 15, 12)
    layout.setSpacing(8)

    title_label = QLabel(server_name)
    title_label.setStyleSheet(
        "font-weight: bold; color: rgb(0, 112, 192); font-size: 15px; border: none; padding-bottom: 2px;")
    layout.addWidget(title_label)

    button_style = """
        QPushButton {
            text-align: left; 
            padding-left: 12px; 
            font-size: 14px; 
            min-height: 36px;
            color: #334155;
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #f1f5f9);
            border: 1px solid #cbd5e1;
            border-radius: 6px;
        }
        QPushButton:hover {
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #e2e8f0);
            border-color: #94a3b8;
        }
        QPushButton:pressed {
            background-color: #e2e8f0;
            border-color: #cbd5e1;
        }
        QPushButton:disabled {
            background-color: #e2e8f0;
            color: #94a3b8;
            border-color: #cbd5e1;
        }
    """

    ping_layout = QHBoxLayout()
    btn_ping = QPushButton(f"Ping {server_name}")
    btn_ping.setStyleSheet(button_style)
    btn_ping.setProperty("current_ip", initial_ip)
    btn_ping.setProperty("server_name", server_name)

    bulb_ping = QLabel()
    bulb_ping.setFixedSize(24, 24)
    set_bulb_color(bulb_ping, "gray")

    ping_layout.addWidget(btn_ping)
    ping_layout.addWidget(bulb_ping)
    layout.addLayout(ping_layout)

    telnet_layout = QHBoxLayout()
    btn_telnet = QPushButton(f"Telnet {server_name} (порт {initial_port})")
    btn_telnet.setStyleSheet(button_style)
    btn_telnet.setProperty("current_ip", initial_ip)
    btn_telnet.setProperty("current_port", initial_port)

    bulb_telnet = QLabel()
    bulb_telnet.setFixedSize(24, 24)
    set_bulb_color(bulb_telnet, "gray")

    telnet_layout.addWidget(btn_telnet)
    telnet_layout.addWidget(bulb_telnet)
    layout.addLayout(telnet_layout)

    btn_ping.clicked.connect(lambda: run_ping(btn_ping, bulb_ping))
    btn_telnet.clicked.connect(lambda: run_telnet(btn_telnet, bulb_telnet))

    bulbs_list.append(bulb_ping)
    bulbs_list.append(bulb_telnet)
    servers_action_list.append((btn_ping, bulb_ping, btn_telnet, bulb_telnet))

    return container


def init_window():
    window = QWidget()
    window.setWindowTitle("Мониторинг сетевой доступности комплексов")
    window.setFixedSize(1000, 760)

    try:
        from PyQt5.QtGui import QIcon
        window.setWindowIcon(QIcon("icon.ico"))
    except Exception:
        pass

    main_layout = QVBoxLayout(window)
    main_layout.setContentsMargins(15, 15, 15, 12)

    lan_dict = {
        "БПЦ": ("10.200.64.101", 9040),
        "P-Server configuration": ("192.168.105.45", 80),
        "P-Server Tomcat": ("192.168.105.45", 8080),
        "P-Server rest": ("192.168.105.45", 5000),
        "Комплат": ("192.168.101.85", 3005),
        "ProView_DN": ("192.168.105.8", 18988),
        "ProView_GRG": ("192.168.105.7", 18988),
        "KAV": ("192.168.104.9", 13000)
    }

    mobile_dict = {
        "БПЦ": ("10.9.1.201", 9040),
        "P-Server configuration": ("10.9.1.8", 80),
        "P-Server Tomcat": ("10.9.1.8", 8080),
        "P-Server rest": ("10.9.1.8", 5000),
        "Комплат": ("10.9.1.13", 3005),
        "ProView_DN": ("10.9.1.3", 18988),
        "ProView_GRG": ("10.9.9.41", 18988),
        "KAV": ("10.9.1.4", 13000)
    }

    networks_data = {"LAN": lan_dict, "3G/4G": mobile_dict}
    all_bulbs = []
    servers_action_list = []

    # 1. Панель управления (сверху)
    top_bar_layout = QHBoxLayout()

    combo_label = QLabel("Режим сети:")
    combo_label.setStyleSheet("font-weight: bold; font-size: 15px; color: #1e293b;")
    mode_selector = QComboBox()
    mode_selector.addItems(["LAN", "3G/4G"])
    mode_selector.setMinimumWidth(120)
    mode_selector.setStyleSheet("""
        QComboBox { font-size: 14px; min-height: 28px; border: 1px solid #cbd5e1; border-radius: 4px; padding-left: 5px; }
    """)

    top_bar_layout.addWidget(combo_label)
    top_bar_layout.addWidget(mode_selector)
    top_bar_layout.addStretch()

    tracert_label = QLabel("Трассировка:")
    tracert_label.setStyleSheet("font-weight: bold; font-size: 15px; color: #1e293b;")

    tracert_combo = QComboBox()
    tracert_combo.addItems(list(lan_dict.keys()))
    tracert_combo.setMinimumWidth(200)
    tracert_combo.setStyleSheet("""
        QComboBox { font-size: 14px; min-height: 28px; border: 1px solid #cbd5e1; border-radius: 4px; padding-left: 5px; }
    """)

    btn_tracert = QPushButton("Запустить Tracert")
    btn_tracert.setStyleSheet("""
        QPushButton {
            font-weight: bold; font-size: 14px; color: #7c2d12;
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffedd5, stop:1 #fed7aa);
            border: 1px solid #fdba74; border-radius: 5px; min-height: 30px; padding: 0 15px;
        }
        QPushButton:hover { background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffedd5, stop:1 #fed7aa); border-color: #f97316; }
        QPushButton:pressed { background-color: #fdba74; border-color: #fdba74; }
    """)

    btn_config = QPushButton("Запрос конфигурации")
    btn_config.setStyleSheet("""
        QPushButton {
            font-weight: bold; font-size: 14px; color: #1e3a8a;
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #dbeafe, stop:1 #bfdbfe);
            border: 1px solid #93c5fd; border-radius: 5px; min-height: 30px; padding: 0 15px;
        }
        QPushButton:hover { background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #dbeafe, stop:1 #93c5fd); border-color: #3b82f6; }
        QPushButton:pressed { background-color: #93c5fd; border-color: #93c5fd; }
    """)

    top_bar_layout.addWidget(tracert_label)
    top_bar_layout.addWidget(tracert_combo)
    top_bar_layout.addWidget(btn_tracert)
    top_bar_layout.addWidget(btn_config)

    main_layout.addLayout(top_bar_layout)
    main_layout.addSpacing(10)

    # 2. Сетка серверов
    grid_layout = QGridLayout()
    grid_layout.setSpacing(12)

    row, col = 0, 0
    for name, connection in lan_dict.items():
        ip, port = connection
        server_widget = create_server_widget(name, ip, port, all_bulbs, servers_action_list)
        grid_layout.addWidget(server_widget, row, col)

        col += 1
        if col > 1:
            col = 0
            row += 1

    main_layout.addLayout(grid_layout)

    # 3. Нижняя панель управления
    bottom_buttons = QVBoxLayout()
    mass_actions_layout = QHBoxLayout()

    style_ping_all = """
        QPushButton {
            font-weight: bold; font-size: 16px; color: #0369a1;
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e0f2fe, stop:1 #bae6fd);
            border: 1px solid #7dd3fc; border-radius: 6px; min-height: 45px;
        }
        QPushButton:hover { background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e0f2fe, stop:1 #7dd3fc); border-color: #0ea5e9; }
        QPushButton:pressed { background-color: #7dd3fc; border-color: #7dd3fc; }
        QPushButton:disabled { background-color: #cbd5e1; color: #94a3b8; border-color: #cbd5e1; }
    """
    style_telnet_all = """
        QPushButton {
            font-weight: bold; font-size: 16px; color: #15803d;
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e8f5e9, stop:1 #c8e6c9);
            border: 1px solid #a1c4a1; border-radius: 6px; min-height: 45px;
        }
        QPushButton:hover { background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e8f5e9, stop:1 #a1c4a1); border-color: #2e7d32; }
        QPushButton:pressed { background-color: #a1c4a1; border-color: #a1c4a1; }
        QPushButton:disabled { background-color: #cbd5e1; color: #94a3b8; border-color: #cbd5e1; }
    """
    style_reset = """
        QPushButton {
            font-weight: bold; font-size: 15px; color: #374151;
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f9fafb, stop:1 #e5e7eb);
            border: 1px solid #d1d5db; border-radius: 6px; min-height: 40px;
        }
        QPushButton:hover { background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f9fafb, stop:1 #d1d5db); border-color: #9ca3af; }
        QPushButton:pressed { background-color: #d1d5db; border-color: #d1d5db; }
    """

    btn_ping_all = QPushButton("Проверить все (Ping)")
    btn_ping_all.setStyleSheet(style_ping_all)
    btn_ping_all.clicked.connect(lambda: check_all_servers("ping", servers_action_list, btn_ping_all))

    btn_telnet_all = QPushButton("Проверить все (Telnet)")
    btn_telnet_all.setStyleSheet(style_telnet_all)
    btn_telnet_all.clicked.connect(lambda: check_all_servers("telnet", servers_action_list, btn_telnet_all))

    mass_actions_layout.addWidget(btn_ping_all)
    mass_actions_layout.addWidget(btn_telnet_all)
    bottom_buttons.addLayout(mass_actions_layout)

    btn_reset = QPushButton("Сбросить все индикаторы")
    btn_reset.setStyleSheet(style_reset)
    btn_reset.clicked.connect(lambda: reset_all_bulbs(all_bulbs))
    bottom_buttons.addWidget(btn_reset)

    # 4. Подвал
    footer_layout = QHBoxLayout()
    support_label = QLabel("ATM Support Department, build 2.22")
    support_label.setStyleSheet(
        "font-size: 9px; color: #94a3b8; font-family: Arial; border: none; background: transparent;")
    footer_layout.addWidget(support_label)

    footer_layout.addStretch()

    bottom_buttons.addLayout(footer_layout)
    main_layout.addLayout(bottom_buttons)

    # Модифицированная логика открытия ссылки (через команду ОС explorer)
    def async_open_url():
        current_mode = mode_selector.currentText()
        url = "http://192.168.105.45/pserver/getPersonalData.php" if current_mode == "LAN" else "http://10.9.1.8/pserver/getPersonalData.php"
        try:
            # Используем Popen для асинхронного открытия URL, чтобы GUI приложения не ждал ответа браузера
            subprocess.Popen(f'start "" "{url}"', shell=True)
        except Exception as e:
            print(f"Ошибка открытия браузера: {e}")

    # Привязка логики
    mode_selector.currentTextChanged.connect(
        lambda text: change_network_mode(text, networks_data, servers_action_list, all_bulbs)
    )
    btn_tracert.clicked.connect(lambda: run_tracert(tracert_combo, servers_action_list))
    btn_config.clicked.connect(async_open_url)

    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    main_window = init_window()
    main_window.show()

    sys.exit(app.exec_())
