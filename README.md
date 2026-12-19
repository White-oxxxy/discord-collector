# Discord Collector

[DiscordObservationFactory](src/infra/adapters/discord/factory.py) принимает объект Discord и [контекст наблюдения](src/infra/adapters/discord/context.py). Результат — [типизированное событие Collector версии 1](src/infra/adapters/message_broker/integration_events/message.py). Для пропущенного события Gateway фабрика возвращает `None`.

[Политика сбора](src/infra/adapters/discord/policies/message.py) определяет доступные поля до загрузки [DTO](src/infra/adapters/discord/dto/message.py) через Adaptix Retort и отбирает медиа. [Валидатор](src/infra/adapters/discord/validators/message.py) проверяет идентификаторы, время и границы импорта. [DiscordMessageConvertor](src/infra/adapters/discord/convertors/message.py) сопоставляет поля DTO, контекста и разрешённого содержимого с полями события через `adaptix.conversion`. [ProtobufEventConvertor](src/infra/adapters/message_broker/protobuf/convertor.py) сериализует событие по закреплённому дескриптору.

[KafkaEventRouter](src/infra/adapters/message_broker/routing.py) определяет топик и непустой ключ по локальному [каталогу 1.9.0](src/infra/adapters/message_broker/protobuf/events.lock). Сообщения и реакции группируются по серверу и каналу, голос — по серверу и участнику, Stage — по серверу и экземпляру эфира. При повторной публикации сохраняются ключ и идентификатор события.

Компоненты доступны через [контейнер Dishka](src/bootstrap/ioc/container.py) в `Scope.APP`. Идентификаторы и время сохраняют типы `UUID` и `datetime` до сериализации. Подключение Gateway и REST, хранение наблюдений и публикация в Kafka остаются отдельными этапами.

## Членство и роли

Для Guild Directory предусмотрены [четыре вида наблюдений](src/infra/adapters/message_broker/integration_events/directory_observation.py) в `discord.collector.directory.v1`. При первом получении фиксируются `observed_at`, устойчивый ключ источника и способ доставки. Явный пустой набор ролей отличается от пропущенного. Время записи аудита передаётся отдельно от времени получения.

В `guild.member.observed` передавайте глобальные поля в `discord_profile`, серверные в `member_profile`. Для ника, глобального имени и хэшей изображений пропускайте неизвестные поля. Явное удаление кодируется через `ObservedProfileText(value=None)`, новое значение через `ObservedProfileText(value="Алиса")`. Заполняйте `occurred_at` каждого блока только при подтверждённом времени изменения.

[Состояние сбора](src/infra/adapters/message_broker/integration_events/history_coverage.py) передаётся в `discord.collector.coverage.v1` вместе с позицией потока наблюдений. В обоих топиках ключом служит `guild_id`. [Проверены](tests/contract/test_directory_observation.py) сериализация и маршрутизация. Разбор пакетов Discord для этих событий и восстановление пропусков предстоит реализовать.

## Входы

| Метод | Источник | Область |
| --- | --- | --- |
| `from_gateway` | Поле `d` события [MESSAGE_CREATE](https://docs.discord.com/developers/events/gateway-events#message-create) с интентом `GUILD_MESSAGES` | Сервер из `guild_id`. Личные и эфемерные сообщения пропускаются |
| `from_update` | [MESSAGE_UPDATE](https://docs.discord.com/developers/events/gateway-events#message-update) | `message.updated` с доступными полями правки |
| `from_delete` | [MESSAGE_DELETE](https://docs.discord.com/developers/events/gateway-events#message-delete) | `message.deleted` с ID сообщения |
| `from_bulk_delete` | [MESSAGE_DELETE_BULK](https://docs.discord.com/developers/events/gateway-events#message-delete-bulk) | `messages.bulk_deleted` с непустым списком ID и общим `observation_id` |
| `from_history` | Один результат [Get Channel Messages](https://docs.discord.com/developers/resources/message#get-channel-messages) | Сервер и канал задаёт задание импорта. Несовпадение ID отклоняется |

Для истории нужны `VIEW_CHANNEL` и `READ_MESSAGE_HISTORY`, для голосового канала также `CONNECT`. Пустой ответ сам по себе не подтверждает полноту истории. В ветках используйте ID самой ветки.

Учитываются все числовые [типы сообщений](https://docs.discord.com/developers/resources/message#message-object-message-types), включая системные уведомления и новые типы. Для вебхука сохраняется `webhook_id`, для пользователя — `author.id` и признак бота. ID передаются десятичными строками. Время отправки берётся из `timestamp`, правки — из `edited_timestamp`.

Создание и импорт используют `message.observed`. Правки и удаления принимаются только для серверов. При частичной правке пропущенные текст и вложения остаются неизвестными. Явный `edited_timestamp: null` означает, что сообщение ещё не редактировали. Такой объект пропускается. Если ключа времени нет, фабрика принимает обновление только при наличии доступного текста или медиа. Для удалений сохраняется время наблюдения. Автор, исполнитель и время действия в событиях удаления отсутствуют.

## Доступ к данным

Вызывающий код передаёт в `ObservationContext` стабильные `observation_id`, `event_id` и время приёма `observed_at`. При повторной публикации одного наблюдения они сохраняются. Импорт и Gateway дают разные наблюдения одного Discord-сообщения.

По умолчанию текст и медиа отключены. Устанавливайте `content_available` только при подтверждённом доступе к содержимому конкретного сообщения с учётом [MESSAGE_CONTENT и исключений](https://docs.discord.com/developers/events/gateway#message-content-intent). Политика сервера отдельно разрешает `collect_text` и `collect_media`. Пустые значения Discord при ограниченном доступе не означают очистку.

Сейчас в медиа входят изображения и GIF из вложений и стикеры из `sticker_items`. При отсутствии MIME-типа используется расширение имени файла. Метаданные вложений не содержат подписанных ссылок CDN. Обработка ссылок в тексте, вложенных объектов и копирование файлов в S3 ещё не подключены.

## Реакции

[DiscordReactionFactory](src/infra/adapters/discord/reaction_factory.py) принимает данные сервера. Для личных сообщений методы Gateway возвращают `None`. Для [событий реакций](https://docs.discord.com/developers/events/gateway-events#message-reaction-add) нужен интент `GUILD_MESSAGE_REACTIONS`.

| Вход | Метод | Событие Collector v1 |
| --- | --- | --- |
| `MESSAGE_REACTION_ADD` | `from_add` | `reaction.added` |
| `MESSAGE_REACTION_REMOVE` | `from_remove` | `reaction.removed` |
| `MESSAGE_REACTION_REMOVE_ALL` | `from_remove_all` | `reaction.cleared` |
| `MESSAGE_REACTION_REMOVE_EMOJI` | `from_remove_emoji` | `reaction.emoji_cleared` |
| Сообщение и страницы [Get Reactions](https://docs.discord.com/developers/resources/message#get-reactions) | `from_snapshot` | `reaction.snapshot` |

[Валидатор](src/infra/adapters/discord/validators/reaction.py) проверяет совпадение `type` и `burst`. [Конвертор](src/infra/adapters/discord/convertors/reaction.py) передаёт `normal` для 0 и `burst` для 1. Пользовательский эмодзи определяется по ID, даже если его имя изменилось или равно `null`. Unicode передаётся целиком. В контракт попадают только ID участников.

Для сверки передайте в `from_snapshot` сообщение с явным массивом `reactions`, контекст, ожидаемые `guild_id`, `channel_id`, `message_id` и все страницы `pages`. Каждая страница объединяет параметры запроса с массивом пользователей из ответа.

```json
{"channel_id":"22","message_id":"33","emoji":{"id":null,"name":"👍"},"type":0,"users":[{"id":"44"}]}
```

Получайте страницы отдельно для каждого эмодзи и типа с помощью `after`. Фабрика проверяет уникальность ключей и сверяет число участников с `count_details.normal`, `count_details.burst` и `count`. При расхождении сбор нужно повторить. Страницы могут меняться между запросами, поэтому совпадение счётчиков не гарантирует атомарный снимок. Явный пустой массив `reactions` при отсутствии страниц даёт подтверждённый пустой снимок. Отсутствие поля считается ошибкой.

## Голос и Stage

[DiscordVoiceFactory](src/infra/adapters/discord/voice_factory.py) работает с [голосовым состоянием](https://docs.discord.com/developers/resources/voice#voice-state-object) одного участника. [DiscordStageFactory](src/infra/adapters/discord/stage_factory.py) обрабатывает один [экземпляр Stage](https://docs.discord.com/developers/resources/stage-instance#stage-instance-object). Для подключения Gateway понадобятся [интенты](https://docs.discord.com/developers/events/gateway#gateway-intents) `GUILD_VOICE_STATES` и `GUILDS`.

| Вход | Метод | Событие Collector v1 |
| --- | --- | --- |
| `VOICE_STATE_UPDATE` | `from_gateway` | `voice.state_observed` |
| Элемент `GUILD_CREATE.voice_states` | `from_snapshot` с ID сервера | `voice.state_observed` из сверки |
| Подтверждённый разрыв наблюдения | `from_interruption` с ID сервера и участника | `voice.observation_interrupted` |
| `STAGE_INSTANCE_CREATE` | `from_create` | `stage.instance_observed` |
| Элемент `GUILD_CREATE.stage_instances` | `from_snapshot` с ID сервера | `stage.instance_observed` из сверки |
| `STAGE_INSTANCE_UPDATE` | `from_update` | `stage.updated` |
| `STAGE_INSTANCE_DELETE` | `from_delete` | `stage.deleted` |

В [GUILD_CREATE](https://docs.discord.com/developers/events/gateway-events#guild-create) элементы `voice_states` получают `guild_id` от родительского сервера. Для подключённого участника нужны `channel_id`, `mute`, `deaf`, `self_mute`, `self_deaf` и `suppress`. Идентификатор сессии, карточка участника и время запроса слова в событие не попадают. Выход передаётся явным `channel_id: null`. Пропущенное поле вызывает ошибку. Для подтверждённого отсутствия при полной сверке используется такой же явный `null` в `from_snapshot`.

При успешном [Resume](https://docs.discord.com/developers/events/gateway#resuming) Discord повторяет пропущенные события. Если непрерывность восстановить нельзя, передайте начало разрыва в контексте `from_interruption` отдельно для каждого затронутого участника. Определение разрыва и перечисление участников остаются задачами клиента Gateway.

Для Stage используется `id` экземпляра эфира. При создании, обнаружении и обновлении передаётся текущая непустая тема длиной до 120 символов. При удалении хватает идентификаторов. Время наблюдения не подтверждает точный момент начала или завершения эфира.

## Проверки

```bash
uv sync --locked --managed-python --python 3.15.1
just test
```

Команды `just unit` и `just contract` работают без сети после установки зависимостей. Для сверки дескриптора используйте `just check-contracts`, для обновления — `just update-contracts`. Эти две команды используют соседний `discord-contracts` либо путь из `DISCORD_CONTRACTS`.
