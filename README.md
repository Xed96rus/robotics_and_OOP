# Репозиторий элективного курса «Робототехника и ООП»

Быстрый старт для `ball_sorter`: скачать проект, собрать интерфейсы ROS 2 Jazzy, запустить тесты и увидеть снимок детектора в топике `/targets_detector/detected_targets`.

## Перед запуском

На хосте нужны Git, Ubuntu 22.04 или новее, Docker Engine 27.5+ с доступом к Docker daemon и Docker Compose V2 2.32+. Текущая конфигурация Compose подключает `/dev/dri` и X11. ROS 2 и colcon входят в образ курса. [Конфигурация Compose](docker/compose.yaml)

## 1. Терминал 1 · хост · скачать проект

При первом запуске клонируйте ветку с сортировщиком в домашний каталог:

```bash
cd ~
git clone --branch feature/ball-sorter-domain https://github.com/Xed96rus/robotics_and_OOP.git robotics-course-project
cd ~/robotics-course-project
```

Если проект уже скачан, перейдите в существующую копию командой `cd ~/robotics-course-project`. Проверьте комплект исходников:

```bash
ls docker/compose.yaml src/ball_sorting_interfaces/package.xml src/ball_sorter/scripts/publish_targets.sh
```

Для запуска из свежего клона каталог `src/` с интерфейсами и скриптом должен быть опубликован в выбранной ветке.

## 2. Терминал 1 · хост · поднять контейнер

Из корня проекта соберите образ, запустите сервис в фоне и откройте его оболочку:

```bash
docker compose -f docker/compose.yaml up -d --build course
docker compose -f docker/compose.yaml ps
docker compose -f docker/compose.yaml exec course bash
```

Команда `ps` должна показать запущенный сервис `course`. После `exec` команды первого терминала выполняются **внутри контейнера**. Корень репозитория смонтирован в `/workspace`.

## 3. Терминал 1 · контейнер · собрать интерфейсы и запустить издатель

```bash
cd /workspace
source /opt/ros/jazzy/setup.bash
colcon build --base-paths src --packages-up-to ball_sorter
source install/setup.bash
ros2 interface show ball_sorting_interfaces/msg/DetectedTargets
python3 -m unittest discover -s tests -v
ros2 run ball_sorter publish_targets.sh
```

При успешной сборке colcon выведет `2 packages finished`. В описании сообщения появятся `header` и массив `targets`, а тесты завершатся с `OK`. Оставьте издатель работать в этом терминале.

## 4. Терминал 2 · получить сообщение

Откройте второй терминал **на хосте** и войдите в тот же контейнер:

```bash
cd ~/robotics-course-project
docker compose -f docker/compose.yaml exec course bash
```

**В контейнере** подключите окружение для новой оболочки и прочитайте один снимок:

```bash
cd /workspace
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 topic echo --once /targets_detector/detected_targets
```

В сообщении должны быть `header.frame_id` со значением `base_link` и три цели в порядке `green_1`, `red_1`, `blue_1`. Это исходные наблюдения детектора. Для просмотра потока уберите `--once`. Частоту можно проверить командой `ros2 topic hz /targets_detector/detected_targets`: ожидается около 10 Гц.

### Запустить планировщик

Оставьте издатель работать в терминале 1. В терминале 2 после просмотра снимка запустите узел:

```bash
ros2 run ball_sorter ball_sorter
```

В третьем терминале на хосте прочитайте один план из того же контейнера:

```bash
cd ~/robotics-course-project
docker compose -f docker/compose.yaml exec course bash -c 'source /workspace/install/setup.bash && ros2 topic echo --once /ball_sorter/plan'
```

Для снимка из скрипта ожидаются три позы красного шара в `base_link`: подвод (0.20, 0.05, 0.13), захват (0.20, 0.05, 0.03), сброс (0.40, −0.20, 0.15). Узел повторяет план каждые 0.1 с, пока есть подходящая цель. Параметры старта: `frame_id`, `blue_bin_drop_pose` и `red_bin_drop_pose` в метрах (xyz), `pregrasp_height` в метрах, `grasp_orientation` (единичный кватернион xyzw) и `plan_period_sec`. Например, для периода 0.5 с используйте `ros2 run ball_sorter ball_sorter --ros-args -p plan_period_sec:=0.5`. Остановите узел через Ctrl+C.

## 5. Завершение и следующий запуск

В первом терминале нажмите Ctrl+C для остановки издателя. Если во втором смотрите поток или частоту, нажмите Ctrl+C и там. Выполните `exit` в каждой оболочке контейнера. Затем **на хосте**:

```bash
cd ~/robotics-course-project
docker compose -f docker/compose.yaml down
```

В следующий раз начните с шага 2. Если контейнер уже работает, сразу выполните `docker compose -f docker/compose.yaml exec course bash`. Для ранее собранных интерфейсов достаточно подключить `source /workspace/install/setup.bash`. После изменения файлов `.msg` повторите сборку из шага 3 и заново подключите окружение в рабочих терминалах.
