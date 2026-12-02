# Ссылки для обзора литературы

Собрано участниками команды 1–2 декабря 2026 года. Это список ссылок, а не обзор.

Проверка 2026-12-02: все 47 ссылок на arXiv открываются, названия и авторы совпадают с описаниями. Из остальных 26 ссылок названия подтверждены у пяти; остальные сайты (AAAI, ScienceDirect, ResearchGate, IEEE, Springer, ACM, OpenReview) автоматический запрос не пускают, это не значит, что ссылки неверны. Аннотации прочитаны только у работ из раздела «Самые близкие аналоги»; полные тексты не читались.

## Самые близкие аналоги

| Чем близок | Работа |
|---|---|
| управление при препятствиях | Robust Multi-Agent Path Finding Method for Obstacles and Environmental Changes in Factory Environments (Park и др., Sensors 2026), https://www.mdpi.com/1424-8220/26/13/4139 — обновляет направляющие правила по отрезкам по данным о препятствиях в реальном времени и перепланирует только затронутых роботов; до 100 роботов, симуляция. Откуда берутся данные о препятствиях, по аннотации не ясно |
| реальный склад с камерами | Multi-Robot Planning and Control from CCTV Camera Networks in a Real Warehouse (Robinson и др., 2026), https://arxiv.org/abs/2606.06762 — 4 робота и 30 камер, планирование прямо в пространстве изображений; камеры там заменяют навигацию роботов, событий и бюджета наблюдений нет |
| интеллектуальное наблюдение | VAP-TAMP, https://arxiv.org/abs/2604.26988 |
| обучаемое управление | Should I Replan?, https://arxiv.org/abs/2604.25567 ; https://ojs.aaai.org/index.php/AAAI/article/view/33614 — по стороннему каталогу это та же Online Guidance Graph Optimization, что и arXiv 2411.16506 (страница AAAI не открылась, не подтверждено) |

Самые важные по мнению собравшего:

- No Need to Stop the Fleet (Ogorelysheva, Howar, Chen; FMAS 2026): https://arxiv.org/abs/2610.08524
- Should I Replan? (Zahrádka и др.): https://arxiv.org/abs/2604.25567
- Online Guidance Graph Optimization (Zang и др., AAAI 2025): https://arxiv.org/abs/2411.16506
- Multi-Agent Robotic Control with Onboard VLMs (Rachwał и др.): https://arxiv.org/abs/2607.07403
- Don't Learn When to Look: https://openreview.net/forum?id=t9le4zM1h7

## Зрение и планирование пути для одного робота

- Wheeled Robots Path Planing and Tracking System Based on Monocular Visual SLAM (Wang, Xu, Wan, 2018): https://arxiv.org/abs/1807.06303 — одна камера на роботе, сетка занятости, A*.
- Vision-Guided Real-Time Obstacle Avoidance and Path Planning Using a Single Overhead Camera (Zakaria, Rahman, Fahim, Itban; ICECTE 2026): https://doi.org/10.1109/ICECTE69292.2026.11429463 — закрытый доступ, открытой копии не найдено. По аннотации: одна потолочная камера, метки ArUco для положения робота, сегментация препятствий YOLOv11-seg, A* по сетке занятости, ПИД-регулятор, команды по UDP; один робот. Авторы пишут, что код открыт, но репозиторий найти не удалось.

## 1. Базовые решатели: lifelong MAPF и LoRR

- Координация сотен автономных машин на складах (система Kiva). Wurman, D'Andrea, Mountz, AI Magazine 2008: https://ojs.aaai.org/index.php/aimagazine/article/view/2082
- Непрерывное планирование для онлайн-задач забора и доставки (MAPD). Ma, Li, Kumar, Koenig, AAMAS 2017: https://arxiv.org/abs/1705.10868
- Lifelong MAPF на крупных складах (RHCR). Li и др., AAAI 2021: https://par.nsf.gov/biblio/10179952-lifelong-multi-agent-path-finding-large-scale-warehouses
- Какая модель MAPF подходит автоматизированному складу. Varambally, Li, Koenig, SoCS 2022: https://idm-lab.org/bib/abstracts/papers/socs22b.pdf
- Координация роботов и проектирование планировки склада. Zhang и др., IJCAI 2023: https://arxiv.org/abs/2305.06436
- Решение-победитель LoRR 2023. Jiang, Zhang, Veerapaneni, Li, SoCS 2024: https://arxiv.org/abs/2404.16162
- Десять тысяч роботов: обучение имитацией для lifelong MAPF. Jiang и др., ICRA 2025: https://arxiv.org/abs/2410.21415
- Multi-Dependency PIBT, 2026: https://arxiv.org/abs/2603.23405
- Долгосрочное планирование с поэтапным обновлением, 2026: https://arxiv.org/abs/2608.06702
- Планирование с учётом реальной динамики и взаимозависимых задач: https://arxiv.org/abs/2408.14527
- «Шоссе» в lifelong MAPF. Li, Sun: https://arxiv.org/abs/2304.04217

## 2. Исполнение плана и решение «перепланировать или ждать»

- MAPF-POST. Hönig и др., ICAPS 2016: https://ojs.aaai.org/index.php/ICAPS/article/download/13796/13645
- Граф зависимостей действий (ADG). Hönig и др., IEEE RA-L 2019: https://whoenig.github.io/publications/2019_RA-L_Hoenig.pdf
- Переключаемый ADG. Berndt и др., 2020: https://arxiv.org/abs/2010.05254
- Переупорядочивание расписаний с отступающим горизонтом. Berndt и др., IEEE T-RO 2024: https://arxiv.org/abs/2312.04190
- Параллельное планирование и исполнение с вероятностными задержками. AAAI 2025: https://ojs.aaai.org/index.php/AAAI/article/download/34506/36661
- Мониторинг исполнения MAPF-плана и решение о перепланировании: https://link.springer.com/chapter/10.1007/978-3-032-25029-2_15
- MAPF при реальных дедлайнах: https://www.researchgate.net/publication/398135155_Bridging_Planning_and_Execution_Multi-Agent_Path_Finding_Under_Real-World_Deadlines
- Should I Replan? Zahrádka и др.: https://arxiv.org/abs/2604.25567
- SCALE: координация разнородного парка. Cao, 2026: https://arxiv.org/abs/2607.00591

## 3. Локальные события и препятствия, не видные в телеметрии

- No Need to Stop the Fleet: изоляция аномалий через «мёртвые зоны». FMAS 2026: https://arxiv.org/abs/2610.08524
- CBS при подвижных препятствиях: https://arxiv.org/abs/2509.26050
- MAPF в динамической среде: обзор и эксперименты, 2026: https://arxiv.org/abs/2606.03735
- Планирование в пространстве, временно занятом работами, 2026: https://arxiv.org/abs/2610.17912
- Планирование при неопределённой скорости роботов: https://arxiv.org/abs/2212.00594
- PECMAN: навигация в неизвестной среде с опорой на восприятие: https://arxiv.org/abs/2605.09344

## 4. Обученный слой над решателем и обучаемые решатели

- Online Guidance Graph Optimization. Zang и др., AAAI 2025: https://arxiv.org/abs/2411.16506
- RL-RH-PP. Zheng и др., JAIR: https://arxiv.org/abs/2603.23838
- Late Autumn: LLM-агенты настраивают решатель под склад, 2026: https://arxiv.org/abs/2611.02391
- Обучаемые правила ветвления для PBS: https://dspace.mit.edu/entities/publication/47abb38f-95ce-4923-9db6-1cc617c8d4d1
- Поиск политик в пространстве программ для MAPF, 2026: https://arxiv.org/abs/2610.25946
- LNS2+RL: https://arxiv.org/abs/2405.17794
- Neural ATTF: https://arxiv.org/abs/2504.15130
- MAPF-GPT. Andreychuk и др.: https://arxiv.org/abs/2409.00134
- Learn to Follow: https://arxiv.org/abs/2310.01207
- Sequence Pathfinder: https://arxiv.org/abs/2509.23778
- PRIMAL2: https://arxiv.org/abs/2010.08184
- Распределение задач и планирование на складе: правила по-прежнему важны: https://arxiv.org/abs/2502.07332

## 5. Компьютерное зрение и VLM на складе

- Управление роботами с VLM на борту. Rachwał и др.: https://arxiv.org/abs/2607.07403
- SAFER-VLM: видеонаблюдение на складе: https://ieeexplore.ieee.org/abstract/document/11396276/
- TIMID: поиск ошибок робота в видео: https://arxiv.org/abs/2603.09782
- Обнаружение аномалий в вертикальных системах перемещения грузов: https://arxiv.org/abs/2605.31487
- Сравнение компактных VLM для аномалий в видеонаблюдении: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12653427/

## 6. Выбор наблюдений и ценность информации

- Don't Learn When to Look: https://openreview.net/forum?id=t9le4zM1h7
- IMAS²: https://arxiv.org/abs/2510.20009
- Одновременный выбор ракурсов и признаков: https://arxiv.org/abs/2012.09328
- Обзор теоретико-решающих подходов к мониторингу среды: https://arxiv.org/abs/2308.02698
- Активное зрительное восприятие (обзор): https://arxiv.org/abs/2512.03687
- Мультимодальное активное восприятие: https://arxiv.org/abs/1712.09716

## 7. Координация AGV: взаимные блокировки и закрытие зон

- Предотвращение блокировок в крупном парке AGV. Chung, Jang, Applied Soft Computing 2024: https://www.sciencedirect.com/science/article/abs/pii/S156849462400499X
- Децентрализованное управление AGV. Draganjac и др., IEEE T-ASE 2016: https://www.researchgate.net/publication/309056924_Decentralized_Control_of_Multi-AGV_Systems_in_Autonomous_Warehousing_Applications
- Приоритетное планирование для согласования траекторий. Čáp и др.: https://arxiv.org/abs/1409.2399
- Иерархическое управление трафиком AGV. Pratissoli и др., 2023: https://www.researchgate.net/publication/371019271_Hierarchical_Traffic_Management_of_Multi-AGV_Systems_With_Deadlock_Prevention_Applied_to_Industrial_Environments

## 8. Исключено из обзора (слабая связь с работой)

- RWARE: https://arxiv.org/abs/2006.07869
- TA-RWARE: https://arxiv.org/abs/2212.11498
- Обучение с подкреплением для складских роботов: https://arxiv.org/abs/2512.04463
- MADQN: https://www.researchgate.net/publication/399794010_MADQN_A_Decentralized_and_Lightweight_Multi-AGV_Coordination_Framework_with_Hybrid_Arbitration_for_Warehouse_Automation
- ETCEN: https://ieeexplore.ieee.org/document/9782398/
- Сети Петри (FCCPN): https://dl.acm.org/doi/fullHtml/10.1145/3638584.3638648
- Иерархическая координация AGV с резервными зонами: https://www.sciencedirect.com/science/article/abs/pii/S1569190X21000228
- Распределённый аукцион, 2024: https://www.sciencedirect.com/science/article/abs/pii/S1569190X24000595
- Маршрутизация AGV на основе A*, MDPI Robotics 2021: https://doi.org/10.3390/robotics10020072
- Приоритетное планирование для хранения и выдачи: https://arxiv.org/abs/2608.07734
- Управление трафиком разнородной техники: https://arxiv.org/abs/2609.10400
- MAPF на графах (обзор). Hang Ma: https://arxiv.org/abs/2206.11319
- Распределение задач между роботами (обзор), Springer 2022: https://link.springer.com/article/10.1007/s43154-022-00087-4
- Распределение задач в команде роботов (обзор). Sims и др.: https://arxiv.org/abs/2207.09650
