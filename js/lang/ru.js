/* ru.js — Russian catalog. Keys are the English source text (see js/i18n.js).
 *
 * Audited by `node .campaign/i18n-extract.mjs --audit`, which lists keys the code uses but this file
 * lacks (they render English) and keys here the code no longer uses (the English was edited).
 *
 * Register: the panel addresses one operator running their own servers — direct, technical, no
 * marketing voice and no formal «Вы» padding. Imperative for buttons ("Удалить", not "Удаление"),
 * infinitive avoided in labels. Established Russian sysadmin loanwords are used where they are what
 * people actually say: интерфейс, нода, прокси, ключ, хендшейк. A person's device is «устройство», its config on one
 * server «подключение» (1.8.12 item 25: «пир» and «развёртывание» are gone from the screens). Product and protocol names
 * (WireGuard, AmneziaWG, WDTT, turn-proxy) are NOT translated.
 */

export const STR = {
  // ── what a save could not keep (§5.4) ──
  // Impersonal «Пропущено», with the count in a parenthesis — the number is interpolated, so it arrives
  // nominative and cannot be declined, and «не сохранена / не сохранены» would have to agree with it. The
  // parenthesis rather than a dash because each clause after the colon carries its own dash («X — не удалось
  // разобрать»), and two dash levels in one line read as one long muddle.
  // budget-ok: toast, wraps
  "Saved — {v1} not kept: {v2}": "Сохранено. Пропущено ({v1}): {v2}",
  "{v1} couldn't be read": "{v1} — не удалось разобрать",
  "{v1} is no longer published by {v2}": "{v1} больше не публикуется источником {v2}",
  "{v1} is no longer a list the panel knows": "{v1} — панель больше не знает такого списка",
  "…and {v1} more": "…и ещё {v1}",

  // ── networks behind a peer (docs/NETWORKS-PLAN.md) ──
  // {node} is a node's own NAME, so no sentence here makes a verb or pronoun agree with it: «{node}: …» or
  // «на {node}» throughout. {peers}/{users} arrive already counted; the users slot reads after «у», so the
  // code passes the genitive noun (gen|user).
  "Networks behind this device": "Сети за этим устройством",
  // NETWORKS P5 — who can reach a network behind a device
  "A date is the last day they can reach these networks; leave it empty for no end.": "Дата — последний день доступа к этим сетям; оставьте пустой, чтобы без срока.",
  "{name}: {devices} on a turn server whose build can't prove who is sending — they can't reach it.": "{name}: {devices} за turn-сервером, сборка которого не подтверждает отправителя, — доступа нет.",
  "{name}: {devices} not connected yet — they reach it once connected.": "{name}: {devices} — подключения ещё не было, доступ появится после него.",
  "{name}: {devices} on a turn server that isn't running.": "{name}: {devices} за turn-сервером, который не запущен.",
  "{name}: {devices} in ildarmaga's raw mode, which can't reach a restricted network.": "{name}: {devices} в raw-режиме ildarmaga, который не может достучаться до сети с ограниченным доступом.",
  "{name}: {devices} not reported by the node yet.": "{name}: {devices} — данных от ноды ещё нет.",
  "{node} runs a version that can't restrict who reaches a network, so it carries this one for nobody — update it.": "{node} работает на версии, которая не умеет ограничивать доступ к сети, поэтому эта сеть там никому не доступна — обновите её.",
  "One of these people no longer exists — remove them and save again.": "Одного из этих людей больше нет — уберите его и сохраните снова.",
  "A date has already passed — pick a later day or leave it empty.": "Дата уже прошла — выберите более поздний день или оставьте поле пустым.",
  "A network can be shared with at most 500 people and groups.": "Открыть сеть можно не более чем 500 людям и группам.",
  "One of these groups no longer exists — remove it and save again.": "Одной из этих групп больше нет — уберите её и сохраните снова.",
  "This page is out of date — reload it, then save again.": "Страница устарела — обновите её и сохраните снова.",
  "Access wasn't saved.": "Доступ не сохранён.",
  "a user who no longer exists": "удалённый пользователь",
  "Networks": "Сети",
  "Networks · {n}": "Сети · {n}",
  "Networks · {name}": "Сети · {name}",
  // NETWORKS §18 — the gaps a use-case walk found: what cuts a gateway off, old nodes, the device's own routing, home ranges
  "This device": "Это устройство",
  "{device} carries {nets} — everyone who reaches them through it loses access.": "{device} проводит {nets} — все, кто попадает туда через него, потеряют доступ.",
  "{device} carries {nets} — everyone who reaches them through it loses access until it's unblocked.": "{device} проводит {nets} — все, кто попадает туда через него, потеряют доступ до разблокировки.",
  "Their devices that carry networks ({devices}) take them down too — everyone who reaches them through those devices loses access.":
    "Через устройства этого пользователя проходят сети ({devices}) — все, кто попадает в них через эти устройства, потеряют доступ.",
  "Their devices that carry networks ({devices}) take them down too — everyone who reaches them through those devices loses access until the user is unblocked.":
    "Через устройства этого пользователя проходят сети ({devices}) — все, кто попадает в них через эти устройства, потеряют доступ до разблокировки пользователя.",
  "{device} stops carrying {nets} on {where} — everyone who reaches them there loses access.": "{device} перестанет проводить {nets} на {where} — все, кто попадал туда там, потеряют доступ.",
  "{device} carries {nets}. On a node you add, they're carried there too — for the same people as now.": "{device} проводит {nets}. На добавленной ноде они тоже будут проводиться — для тех же людей, что и сейчас.",
  // budget-ok: notice, wraps
  "{device} carries {nets}. On a node you add, they're carried there too, and every device on that node can reach them. Open Networks to limit who.":
    "{device} проводит {nets}. На добавленной ноде они тоже будут проводиться, и туда сможет попасть любое устройство на этой ноде. Ограничить доступ можно в окне «Сети».",
  // budget-ok: notice, wraps
  "{nodes} runs an older version that can't limit who reaches a network, so with this choice nobody reaches them there — {name} included. Update {nodes}, or choose “{everyone}”.":
    "{nodes} работает на старой версии, которая не умеет ограничивать доступ к сети, поэтому с таким выбором туда никто не попадёт — и {name} тоже. Обновите {nodes} или выберите «{everyone}».",
  // budget-ok: notice, wraps
  "{nodes} runs an older version that can't limit who reaches a network, so with this choice nobody reaches them there. Update {nodes}, or choose “{everyone}”.":
    "{nodes} работает на старой версии, которая не умеет ограничивать доступ к сети, поэтому с таким выбором туда никто не попадёт. Обновите {nodes} или выберите «{everyone}».",
  "Saving with no networks removes them — you'll be asked first.": "Если сохранить пустое поле, сети будут удалены — сначала появится подтверждение.",
  "Someone changed these networks while this window was open. Cancel and open it again to see the latest.":
    "Пока окно было открыто, кто-то изменил эти сети. Нажмите «Отмена» и откройте окно снова, чтобы увидеть актуальное.",
  // budget-ok: notice, wraps
  "Many home routers use {list}. Anyone whose home network uses the same addresses can't reach it from home — their own network wins — though it still works on mobile data. If you can, renumber this network to something rarer, like 10.57.20.0/24.":
    "Диапазон {list} используют многие домашние роутеры. У кого дома сеть с такими же адресами, тот не попадёт в неё из дома — побеждает домашняя сеть, — хотя через мобильный интернет всё работает. Если можете, перенумеруйте эту сеть во что-то более редкое, например 10.57.20.0/24.",
  "Checking these networks…": "Проверяем эти сети…",
  // budget-ok: notice, wraps
  "This device's config for {node} doesn't route {subnet}, so its answers to clients leave through its own internet connection and never arrive. Add {subnet} to its routing with the gear above and re-import its config.":
    "Конфиг этого устройства для {node} не маршрутизирует {subnet}, поэтому его ответы клиентам уходят через его собственный интернет и не доходят. Добавьте {subnet} в маршруты шестерёнкой выше и заново импортируйте конфиг.",
  "waiting for {node}": "ждёт {node}",
  "carried once saved": "будет проводиться после сохранения",
  "{node} hasn't routed it yet — it does on its next sync, usually within a minute.": "{node} ещё не проложила маршрут — сделает это при следующей синхронизации, обычно в течение минуты.",
  "A widened device reaches these networks only after its user re-imports the config or refreshes their subscription.":
    "Устройство с расширенными маршрутами попадёт в эти сети только после того, как пользователь заново импортирует конфиг или обновит подписку.",
  "Networks this device routes for, like the office LAN behind a router. Clients on the same node reach them through it.":
    "Сети, для которых это устройство служит шлюзом, например офисная сеть за роутером. Клиенты на той же ноде попадают туда через него.",
  "Only {name}": "Только {name}",
  "People you choose": "Выбранные люди",
  // the People window and the per-node counts (NETWORKS §18.2) — sized for 2 people or 200
  "Shared with {users}": "Доступ: {users}",
  "Choose people": "Выбрать людей",
  "{name} always has access, as the owner, and so do the people you choose.": "Владелец, {name}, имеет доступ всегда — как и выбранные люди.",
  "Only the people you choose have access.": "Доступ есть только у выбранных людей.",
  "Nobody has access yet — choose people, or pick “{everyone}”.": "Пока ни у кого нет доступа — выберите людей или «{everyone}».",
  "no device": "нет устройств",
  "{devices} with access": "с доступом: {devices}",
  "no device reaches it yet": "пока ни одно устройство не доходит",
  "no device here": "здесь нет устройств",
  "People with access": "Кому открыт доступ",
  "{users} chosen": "Выбрано: {users}",
  "{name} always has access, as the owner.": "Владелец, {name}, имеет доступ всегда.",
  "Filter the list…": "Фильтр по списку…",
  "Devices": "Устройства",
  "Access until": "Доступ до",
  "Nobody on the list matches “{q}”.": "В списке нет совпадений с «{q}».",
  "Nobody yet — add people or groups with the search above.": "Пока никого — добавьте людей или группы через поиск выше.",
  "{peers} of {users} can reach it": "Доступ есть: {peers} у {users}",
  "Nobody on {node} can reach it yet": "На {node} пока ни у кого нет доступа",
  "Every client on {node} can reach it: {peers} of {users}": "Доступ есть у любого клиента на {node}: {peers} у {users}",
  "No other client is on {node} yet — anyone added there will reach it": "На {node} пока нет других клиентов — любой, кого туда добавят, получит доступ",
  "{peers} route around it — see “Narrowed routing” below": "Маршрутизация не включает эту сеть: {peers} — см. «Сужена маршрутизация» ниже",
  "{devices} not connected yet — they reach it once connected": "Ещё не подключены: {devices} — доступ появится после подключения",
  "{peers} aren't among the people with access": "Нет среди тех, у кого есть доступ: {peers}",
  "{devices} on turn servers that can't reach a restricted network": "За turn-серверами, которые не могут попасть в сеть с ограниченным доступом: {devices}",
  "Access has ended for {users}": "Доступ закончился: {users}",
  // ── user groups (docs/GROUPS-PLAN.md) ──
  // {groups}/{members}/{users} arrive already counted and nominative, so they sit after a colon or in a list — never as the subject
  // a Russian verb would have to agree with (the plural() trap, NETWORKS §16).
  "Access has ended for {groups}": "Доступ закончился: {groups}",
  "Shared with {groups} and {users}": "Доступ: {groups} и {users}",
  "Shared with {groups}": "Доступ: {groups}",
  "{groups} and {users} chosen": "Выбрано: {groups} и {users}",
  "{groups} chosen": "Выбрано: {groups}",
  "Add a person or group…": "Добавить человека или группу…",
  "col|User or group": "Пользователь или группа",
  "a group that no longer exists": "удалённая группа",
  "{users} with no device here": "Без устройств здесь: {users}",
  "Groups": "Группы",
  // ── a user's sheet: the way into a group, and the two counts a list shows beside a name ──
  // «Добавить в группу…» is the placeholder of a list that ADDS: the chips below it are the groups they are already in, so the
  // verb carries the whole meaning and no second word is needed. The toast avoids a past-tense verb agreeing with a name of
  // unknown gender («добавлен/добавлена») — «теперь в группе» states the result instead.
  "Add to a group": "Добавить в группу",
  // The field's own one-line note, in the shape the other labels use («ДОСТУП ИСТЕКАЕТ — вся подписка…»): what a group DOES,
  // short enough to sit under the label instead of a paragraph under the control.
  "— members reach each other's devices, and a network can be shared with the group": "— участники видят устройства друг друга, а сеть можно открыть всей группе",
  "{name} is no longer in {group}.": "{name} — больше не в группе «{group}».",
  "They lose the networks shared with this group, unless they're shared with them another way: {devices}.": "Он потеряет сети, открытые этой группе, — если они не открыты ему другим способом: {devices}.",
  "Create new group…": "Создать группу…",
  "{name} is now in {group}.": "{name} — теперь в группе «{group}».",
  // The counts' aria labels: no name in them, because a screen reader has just read the row's own name, and a Russian name
  // interpolated into a case the sentence needs cannot be declined.
  // The counts' aria labels name no person: a screen reader has just read the row's own name, and a Russian name interpolated
  // into the case a sentence needs cannot be declined.
  "Reaches {v1} online now": "Сейчас доступно {v1}",
  "Reaches {v1}, none online": "Доступно {v1}, ни одна не онлайн",
  "Can reach": "Есть доступ к",
  "Devices the group can reach": "Устройства, доступные группе",
  "none the group can reach": "нет доступных группе",
  "{n} not counted: Private, or on an interface that doesn't let others in.": "{n} не в счёт: приватные или на интерфейсе, закрытом для других.",
  "{name}: {n} the group can reach, of {total}": "{name}: доступно группе — {n} из {total}",
  "Nobody — no shared group, and no interface here is open to everyone.": "Никого: общих групп нет, и ни один интерфейс здесь не открыт всем.",
  "Nothing beyond the internet.": "Ничего, кроме интернета.",
  "Users, groups or messages": "Пользователи, группы или сообщения",
  "Users or groups": "Пользователи или группы",
  "All groups": "Все группы",
  "Of which {v1} was already on the counters.": "Из них {v1} уже было на счётчиках.",
  "Show only users with a device online": "Показать только пользователей с устройством в сети",
  "Traffic — graph and members": "Трафик — график и участники",
  "Members · {n}": "Участники · {n}",
  "No members yet": "Участников пока нет",
  "Add people to this group and their traffic appears here.": "Добавьте людей в группу — их трафик появится здесь.",
  "This group was deleted": "Эта группа удалена",
  "{name} users": "{name}: пользователи",
  "Total users": "Всего пользователей",
  "All time": "За всё время",
  "Today": "Сегодня",
  "Last 7 days": "Последние 7 дней",
  "Traffic window": "Период трафика",
  "The window the traffic figures count — in the panel's days (Settings → Display)": "Период, за который считается трафик, — в днях панели (Настройки → Отображение)",
  "col|Group": "Группа",
  "col|Members": "Участники",
  "col|Networks": "Сети",
  "Add members": "Добавить участников",
  "Double-click to edit the group": "Двойной щелчок — изменить группу",
  "Show this group on the users list": "Показать эту группу в списке пользователей",
  "Every member's devices added together — someone in two groups counts in both.": "Сумма по устройствам всех участников — человек из двух групп учтён в обеих.",
  "Search groups or members…": "Поиск по группам и участникам…",
  "New group": "Новая группа",
  "No groups yet": "Групп пока нет",
  "Put people in a group to share a network with all of them at once, from a device's Networks window.":
    "Объедините людей в группу, чтобы открывать сеть сразу всем — в окне «Сети» устройства.",
  "Members": "Участники",
  "No members yet.": "Участников пока нет.",
  "Devices whose networks are shared with {name}: {n}": "Устройства, чьи сети открыты группе {name}: {n}",
  "Networks shared with this group": "Сети, открытые этой группе",
  "None yet — share a network from a device's Networks window.": "Пока нет — сеть открывают в окне «Сети» устройства.",
  "Edit group": "Изменить группу",
  "Delete group": "Удалить группу",
  "Delete group · {name}": "Удалить группу · {name}",
  "Its members stay as users; only the group is deleted.": "Участники останутся пользователями — удаляется только группа.",
  // budget-ok: confirm body, wraps
  "Networks shared with it stop being reachable for its members, unless they're shared with them another way: {devices}.":
    "Сети, открытые этой группе, станут недоступны её участникам, если доступ не открыт им иначе: {devices}.",
  "Group deleted.": "Группа удалена.",
  "The group wasn't deleted.": "Группа не удалена.",
  "Group · {name}": "Группа · {name}",
  "This group no longer exists.": "Этой группы больше нет.",
  "Create group": "Создать группу",
  "Ivanov family": "Семья Ивановых",
  "Give the group a name.": "Дайте группе название.",
  "The group wasn't saved.": "Группа не сохранена.",
  "Group saved.": "Группа сохранена.",
  "Group created.": "Группа создана.",
  "Remove {name} from the group": "Убрать {name} из группы",
  "No members yet — add people with the search above.": "Участников пока нет — добавьте людей через поиск выше.",
  // budget-ok: hint, wraps
  "Networks shared with this group: {devices}. Everyone you add reaches them; anyone you remove loses them, unless they're shared with them another way.":
    "Этой группе открыты сети: {devices}. Каждый, кого вы добавите, получит к ним доступ; каждый, кого уберёте, потеряет его, если доступ не открыт ему иначе.",
  "{names} and {n} more": "{names} и ещё {n}",
  "Not in any group.": "Не состоит ни в одной группе.",
  // the panel's own words for a group (activity verbs, refusals) — stored in English, translated on display
  "Created group": "Создана группа",
  "Renamed group": "Переименована группа",
  "Changed group members": "Изменён состав группы",
  "Deleted group": "Удалена группа",
  "{count}": "{count}",
  "a group with this name already exists": "группа с таким названием уже есть",
  "the access level must be everyone, user or none": "уровень доступа должен быть everyone, user или none",
  // DEVICE ACCESS (docs/DEVICE-ACCESS-PLAN.md §10.6)
  "Who can open connections to devices here": "Кто может открывать соединения к устройствам здесь",
  "Everyone on this node": "Все на этой ноде",
  "Same user and their groups": "Тот же пользователь и его группы",
  "Nobody": "Никто",
  "Not enforced on {node} — it runs an older version. Update it.": "Не действует на {node} — там старая версия. Обновите ноду.",
  "Couldn't apply on {node}: {detail}": "Не удалось применить на {node}: {detail}",
  "Packets to devices here stopped since {when}: {n}": "Остановлено пакетов к устройствам здесь с {when}: {n}",
  "Applies on {node}'s next sync.": "Применится при следующей синхронизации {node}.",
  "Not enforced on {node} — this interface's subnet overlaps another interface's.": "Не действует на {node} — подсеть этого интерфейса пересекается с подсетью другого.",
  "Not enforced on {node} — the node can't read this interface's address.": "Не действует на {node} — нода не может прочитать адрес этого интерфейса.",
  "Not enforced on {node} — the node doesn't run this interface.": "Не действует на {node} — на ноде нет этого интерфейса.",
  "Not enforced on {node}.": "Не действует на {node}.",
  "Couldn't apply the latest change on {node}: {detail}. The previous rules stay in force.": "Не удалось применить последнее изменение на {node}: {detail}. Действуют прежние правила.",
  "This server build can't prove which user a device connected over RAW belongs to, so no other device can reach those devices.": "Эта сборка сервера не может подтвердить, какому пользователю принадлежит устройство, подключённое через RAW, поэтому ни одно другое устройство до таких устройств не достучится.",
  "reach|not updated": "не обновлено",
  "Any device on this node can open connections to devices here. Internet access and networks behind devices are not affected.": "Любое устройство на этой ноде может открывать соединения к устройствам здесь. На доступ в интернет и на сети за устройствами это не влияет.",
  "No other device can open connections to devices here; their own connections still work. Internet access and networks behind devices are not affected.": "Никакое другое устройство не может открывать соединения к устройствам здесь; их собственные соединения работают. На доступ в интернет и на сети за устройствами это не влияет.",
  "A device here can be reached by its user's other devices on this node and by users who share a group with them. Internet access and networks behind devices are not affected.": "Устройство здесь доступно другим устройствам его пользователя на этой ноде и пользователям, с которыми у него общая группа. На доступ в интернет и на сети за устройствами это не влияет.",
  "This server build can't prove which user a device belongs to, so no other device can reach any device here.": "Эта сборка сервера не может подтвердить, какому пользователю принадлежит устройство, поэтому ни одно другое устройство не достучится до устройств здесь.",
  "Devices reachable by": "Устройства доступны",
  "Not enforced on {node} — update it": "Не действует на {node} — обновите ноду",
  "reach|not enforced": "не действует",
  "Everyone on this node can open connections to devices here": "Все на этой ноде могут открывать соединения к устройствам здесь",
  "reach|everyone": "всем на ноде",
  "Nobody can open connections to devices here": "Никто не может открывать соединения к устройствам здесь",
  "reach|nobody": "никому",
  "Only the same user's devices and their groups can open connections to devices here": "Открывать соединения к устройствам здесь могут только устройства того же пользователя и его групп",
  "reach|user + groups": "только своим",
  "Devices now reach only their own user's devices and their groups' — {n} packets to other devices have been stopped. Put users who should reach each other in a group, or set an interface to Everyone.": "Теперь устройства видят только устройства своего пользователя и его групп — остановлено пакетов к чужим устройствам: {n}. Объедините в группу тех, кто должен видеть друг друга, или выберите для интерфейса «Все на этой ноде».",
  "Other devices reach this one at its tunnel address only as its interface allows — “Who can open connections to devices here”, in the interface's settings.": "Другие устройства достучатся до этого по туннельному адресу, только если это разрешает его интерфейс — «Кто может открывать соединения к устройствам здесь» в настройках интерфейса.",
  "Who can open connections to devices on new interfaces": "Кто может открывать соединения к устройствам на новых интерфейсах",
  "Applies to interfaces created from now on.": "Действует для интерфейсов, созданных с этого момента.",
  "Existing interfaces set to “Everyone on this node”: {n}": "Существующих интерфейсов с уровнем «Все на этой ноде»: {n}",
  "No existing interface is set to “Everyone on this node”.": "Ни у одного существующего интерфейса нет уровня «Все на этой ноде».",
  "Interfaces set to “Everyone on this node”": "Интерфейсы с уровнем «Все на этой ноде»",
  "Any device on the node can open connections to devices on these interfaces. Open one to change its level.": "Любое устройство на ноде может открывать соединения с устройствами на этих интерфейсах. Откройте интерфейс, чтобы изменить уровень.",
  "Filter by node or interface…": "Фильтр по ноде или интерфейсу…",
  "No interface matches “{q}”.": "Ни один интерфейс не подходит под «{q}».",
  "unknown group": "неизвестная группа",
  "users must be a list of user ids": "users должен быть списком id пользователей",
  "add and remove must be lists of user ids": "add и remove должны быть списками id пользователей",
  "{total} other devices on {node}: {ok} can reach it, {soon} not yet, {no} can't":
    "Других устройств на {node}: {total}; доступ есть: {ok}, пока нет: {soon}, нет: {no}",
  "Who can reach it on {node}": "Кто может попасть сюда на {node}",
  "This device's address on {node}": "Адрес этого устройства на {node}",
  "Everyone on {node}": "Все на {node}",
  "Everyone on its nodes": "Все на его нодах",
  "Only {name}'s own devices on the same node reach them.": "Туда попадают только устройства {name} на той же ноде.",
  "Every device on the same node reaches them — the report below says how many.": "Туда попадает любое устройство на той же ноде — сколько их, сказано ниже.",
  "Remove networks": "Удалить сети",
  "Remove networks?": "Удалить сети?",
  "{device} stops routing {nets}. Everyone who reaches them through it loses access.":
    "{device} перестанет маршрутизировать {nets}. Все, кто попадал туда через него, потеряют доступ.",
  "Who can reach these networks": "Кому доступны эти сети",
  "Add a person…": "Добавить человека…",
  "Last day {name} can reach them — leave empty for no end": "Последний день доступа для {name} — оставьте пустым, чтобы без срока",
  "Stop sharing with {name}": "Закрыть доступ для {name}",
  "everyone is already added": "все уже добавлены",
  "{node} couldn't apply the restriction, so nobody reaches these networks there until it can: {detail}": "{node} не смогла применить ограничение, поэтому там эти сети никому не доступны, пока не сможет: {detail}",
  "{node} hasn't confirmed the restriction yet — it does on its next sync.": "{node} ещё не подтвердила ограничение — подтвердит при следующей синхронизации.",
  "Devices on the network behind {device} ({nets}) can't reach it either — {owner} isn't among the people with access.":
    "Устройства в сети за {device} ({nets}) тоже сюда не попадут — у владельца, {owner}, нет доступа.",
  "Devices on the network behind {device} ({nets}) can't reach it either — that device has no owner, so it can't be given access.":
    "Устройства в сети за {device} ({nets}) тоже сюда не попадут — у этого устройства нет владельца, поэтому ему нельзя открыть доступ.",
  "{devices}, added {date}": "{devices}, добавлен {date}",
  "Connection test": "Проверка связи",
  "Saved. The device uses the new settings once its config is re-imported.": "Сохранено. Устройство применит новые настройки после повторного импорта конфига.",
  "Settings weren't saved.": "Настройки не сохранены.",
  // budget-ok: hover bubble, wraps
  "This device's config doesn't route {subnet}, so its answers to clients leave through its own internet connection and never arrive. Add {subnet} with the gear, then re-import its config.":
    "Конфиг этого устройства не маршрутизирует {subnet}, поэтому его ответы клиентам уходят через его собственный интернет и не доходят. Добавьте {subnet} через шестерёнку, затем заново импортируйте конфиг.",
  // budget-ok: hover bubble, wraps
  "This device's config sends all its traffic into the tunnel — the usual setup for a phone or laptop.":
    "Конфиг этого устройства отправляет в туннель весь трафик — обычная настройка для телефона или ноутбука.",
  "To carry only this device's networks, set the routing to {subnet}.": "Чтобы проводить только сети этого устройства, укажите маршрут {subnet}.",
  "Turn on NAT (masquerading) for this tunnel on the router, otherwise devices behind it have no internet through {node}, or bypass blocking and routing.":
    "Включите на роутере NAT (маскарадинг) для этого туннеля, иначе устройства за ним останутся без интернета через {node} или будут выходить в обход блокировок и маршрутов.",
  "This device's config sends only {allowed} into the tunnel; everything else uses its own internet connection.":
    "Конфиг этого устройства отправляет в туннель только {allowed}; всё остальное идёт через его собственный интернет.",
  "It's sent by {node} itself, so it answers the same whoever this is shared with.": "Проверку отправляет сама {node}, поэтому ответ не зависит от того, кому открыт доступ.",
  "shared until {date}": "доступ до {date}",
  "shared with this user": "доступ открыт этому пользователю",
  "open to everyone on the node": "открыта всем на ноде",
  "{prefix} on {node}": "{prefix} на {node}",
  "{total} of this user's devices on {node}: {ok} reach it, {no} leave it out of their routing, {unk} unknown":
    "Устройств этого пользователя на {node}: {total}; доходят: {ok}, не включают в маршруты: {no}, неизвестно: {unk}",
  "Couldn't check these networks.": "Не удалось проверить эти сети.",
  "Networks saved.": "Сети сохранены.",
  "Networks removed.": "Сети удалены.",
  "Networks weren't saved.": "Сети не сохранены.",
  "carried": "проводится",
  "refused by the node": "нода отказала",
  "not carried": "не проводится",
  "Narrowed routing, can't reach it: {peers}": "Сужена маршрутизация, доступа нет: {peers}",
  "Edit routing": "Изменить маршруты",
  "Set up the device's side": "Настройка на стороне устройства",
  // The far side, per kind of device (NETWORKS §18). Keenetic's own Russian UI labels are quoted as the router shows them.
  "OpenWrt router": "Роутер OpenWrt",
  "Linux computer": "Компьютер с Linux",
  "Where the tunnel runs": "Где работает туннель",
  "The node sends traffic to this device; the device has to pass it on to its network and send the answers back. Where does the tunnel run?":
    "Нода отправляет трафик на это устройство, а оно должно передать его в свою сеть и вернуть ответы. Где работает туннель?",
  // budget-ok: disclosure body, wraps
  "Every client arrives from {subnet} — the node gives clients of its other interfaces its own address there — so the device only needs to send {subnet} back.":
    "Все клиенты приходят из {subnet} — клиентам других своих интерфейсов нода даёт здесь свой адрес, — поэтому устройству достаточно отправлять обратно только {subnet}.",
  // budget-ok: disclosure body, wraps
  "On the OpenWrt router itself (22.03 or newer). Put the section name that “{cmd}” prints in place of <peer-section>, and the tunnel's interface name in place of <wg-interface>. Nothing needs translating — the router is already its network's gateway.":
    "На самом роутере OpenWrt (22.03 или новее). Вместо <peer-section> подставьте имя секции, которое выводит «{cmd}», а вместо <wg-interface> — имя интерфейса туннеля. Транслировать ничего не нужно — роутер и так шлюз своей сети.",
  // budget-ok: disclosure body, wraps
  "Saved to the router's memory, so it survives a reboot, and safe to run again. The tunnel must be in no other firewall zone, wan or lan — “{cmd}” should name only swg.":
    "Настройки сохраняются в память роутера и переживают перезагрузку, а команды можно запускать повторно. Туннель не должен входить ни в какую другую зону файрвола, ни в wan, ни в lan, — «{cmd}» должна называть только swg.",
  // budget-ok: disclosure body, wraps
  "On the MikroTik itself (RouterOS 7), with its WireGuard interface in place of <wg-interface>. Nothing needs translating, and RouterOS saves changes as you make them.":
    "На самом MikroTik (RouterOS 7), подставив его интерфейс WireGuard вместо <wg-interface>. Транслировать ничего не нужно, а RouterOS сохраняет изменения сразу.",
  // budget-ok: disclosure body, wraps
  "Keep the tunnel out of the WAN interface list. The stock firewall then lets it reach the network; if yours isn't the stock one, allow forwarding from <wg-interface> to the LAN.":
    "Не добавляйте туннель в список интерфейсов WAN — тогда стандартный файрвол пропускает его в сеть. Если файрвол у вас не стандартный, разрешите пересылку из <wg-interface> в LAN.",
  "In the Keenetic web interface (KeeneticOS 5), no commands:": "В веб-интерфейсе Keenetic (KeeneticOS 5), без команд:",
  // budget-ok: disclosure body, wraps
  "Internet → Other connections → open this WireGuard connection. Check that “Use for accessing the Internet” is off, and in the peer's settings set “Allowed v4 IPs” to {subnet}. Save.":
    "Интернет → Другие подключения → откройте это подключение WireGuard. Проверьте, что «Использовать для выхода в интернет» выключено, и в настройке пира укажите в «Разрешенные IPv4-подсети» {subnet}. Сохраните.",
  // budget-ok: disclosure body, wraps
  "Network Rules → Routing → IPv4 routes → Create: “Route to network”, destination network address {addr}, subnet mask {mask}, Interface: this WireGuard connection, “Add automatically” ticked. Save.":
    "Сетевые правила → Маршрутизация → IPv4-маршруты → Добавить: «Маршрут до сети», адрес сети назначения {addr}, маска подсети {mask}, «Интерфейс» — это подключение WireGuard, «Добавлять автоматически» отмечено. Сохраните.",
  // budget-ok: disclosure body, wraps
  "Network Rules → Firewall → IPv4 → Add rule: Interface: this WireGuard connection, Action “Permit”, Source and Destination “Any”, Protocol “IPV4”. Save. The tunnel blocks incoming traffic until it has this rule.":
    "Сетевые правила → Межсетевой экран → IPv4 → Добавить правило: «Интерфейс» — это подключение WireGuard, «Действие» — «Разрешить», источник и назначение — «Любой», «Протокол» — «IPV4». Сохраните. Пока этого правила нет, туннель блокирует входящий трафик.",
  // budget-ok: disclosure body, wraps
  "On a Linux computer on that network that runs the tunnel with wg-quick — a Raspberry Pi, a NAS, a server; NetworkManager ignores these lines. Add them to its tunnel config, with its network card (the name after “dev” in “ip route show default”) in place of <lan-device>:":
    "На компьютере с Linux в этой сети, где туннель поднят через wg-quick, — Raspberry Pi, NAS, сервер; NetworkManager эти строки игнорирует. Добавьте их в конфиг туннеля, подставив вместо <lan-device> сетевую карту (имя после «dev» в выводе «ip route show default»):",
  "Then run this once, as root, with the tunnel's name in place of <wg-interface>:": "Затем один раз выполните это от root, подставив имя туннеля вместо <wg-interface>:",
  // budget-ok: disclosure body, wraps
  "The rules come back every time the tunnel starts, and the tunnel starts at boot; the computer's own internet stays off the tunnel. If it runs ufw, also run “ufw allow in on <wg-interface>”.":
    "Правила восстанавливаются при каждом запуске туннеля, а туннель запускается при загрузке; собственный интернет компьютера идёт мимо туннеля. Если на нём работает ufw, выполните ещё «ufw allow in on <wg-interface>».",
  // budget-ok: disclosure body, wraps
  "Devices on the network see these connections come from {subnet}. Some answer only their own network — Windows file sharing and ping, for example — and a computer running its own VPN may send its answers into that VPN. If one doesn't answer, allow {subnet} in its firewall, or route {subnet} to the router on it.":
    "Устройства в сети видят эти подключения из {subnet}. Некоторые отвечают только своей сети — например, общие папки Windows и ping, — а компьютер со своим VPN может отправлять ответы в этот VPN. Если устройство не отвечает, разрешите {subnet} в его файрволе или направьте на нём {subnet} на роутер.",
  // budget-ok: disclosure body, wraps
  "Windows and macOS can be set up as the gateway, but not with a few lines that survive a restart — use a router or a Linux computer.":
    "Windows и macOS можно настроить шлюзом, но не несколькими строками, которые переживут перезагрузку, — используйте роутер или компьютер с Linux.",
  "an unnamed device": "устройство без имени",
  "another device": "другое устройство",
  "{p} isn't a network address.": "{p} — не адрес сети.",
  "{p} is IPv6 — only IPv4 networks can be carried.": "{p} — это IPv6, а проводить можно только сети IPv4.",
  "{p} would send all of the node's internet traffic into this device.": "{p} отправил бы в это устройство весь интернет-трафик ноды.",
  "{p} is a reserved range — loopback, link-local, multicast or cloud metadata.": "{p} — зарезервированный диапазон: loopback, link-local, multicast или метаданные облака.",
  "{node} is already on {p} ({a}), so its clients reach it without a gateway device.": "{node} уже в сети {p} ({a}) — клиенты этой ноды попадают туда без шлюза.",
  "Blocked, so {peers} of {users} lose these networks until it is unblocked — their devices keep sending that traffic into the tunnel, where nothing answers.":
    "Устройство заблокировано — эти сети недоступны до разблокировки: {peers} у {users}. Их устройства по-прежнему отправляют этот трафик в туннель, где никто не отвечает.",
  "Who loses these networks: {peers}": "Кто теряет эти сети: {peers}",
  "Clients of {ifaces} on {node} that use a DNS server on {p} skip Force DNS: those lookups aren't blocked or routed by name.":
    "Клиенты {ifaces} на {node}, которые используют DNS-сервер в сети {p}, обходят Force DNS: такие запросы не блокируются и не маршрутизируются по имени.",
  "{node} is already on {p} ({a}), but it keeps its clients off that network. Turn on “Clients can reach it” under Local network on {node} to let them in.":
    "{node} уже в сети {p} ({a}), но не пускает туда своих клиентов. Чтобы пустить их, включите «Клиентам доступна» в разделе «Локальная сеть» на {node}.",
  "{p} overlaps a tunnel subnet on {node} ({a}).": "{p} пересекается с подсетью туннеля на {node} ({a}).",
  "{p} overlaps a mesh link on {node} ({a}).": "{p} пересекается с меш-связью на {node} ({a}).",
  "{p} contains {a}, the gateway {node} reaches the internet through.": "В {p} входит {a} — шлюз, через который {node} выходит в интернет.",
  "{p} contains {a}, the address {node} reaches this panel by.": "В {p} входит {a} — адрес, по которому {node} достаёт до этой панели.",
  "{p} contains {a}, the DNS server {node} depends on — it could no longer find this panel.": "В {p} входит {a} — DNS-сервер, от которого зависит {node}: без него панель будет не найти.",
  "{node} can't tell which DNS server it depends on, so it carries no networks.": "{node}: не удаётся определить, от какого DNS-сервера зависит нода, поэтому сети не проводятся.",
  "{node} runs a version that can't check a route is safe — update it to carry networks.": "{node}: версия ноды не умеет проверять безопасность маршрута — обновите её, чтобы проводить сети.",
  "{node} hasn't reported yet; the network waits until it does.": "От {node} ещё нет отчёта — сеть ждёт его.",
  "{node} hasn't finished a sync yet; the network waits.": "{node}: синхронизация ещё не завершилась, сеть ждёт.",
  "MRTT can't carry home networks yet.": "MRTT пока не умеет передавать домашние сети.",
  "The device's WDTT server ({fork}) can't carry networks. Those of {list} can.": "Сервер WDTT этого устройства ({fork}) не умеет проводить сети. Умеют серверы {list}.",
  "{node} runs a version that can't carry networks through csqtt and WDTT — update it, they won't work without that.": "{node}: эта версия ноды не умеет проводить сети через csqtt и WDTT. Обновите её, без этого они не заработают.",
  "The device's server on {node} (version {a}) can't carry networks. Update it, they won't work without that.": "Сервер этого устройства на {node} (версия {a}) не умеет проводить сети. Обновите его, без этого они не заработают.",
  "The device's server on {node} can't carry networks. Update it, they won't work without that.": "Сервер этого устройства на {node} не умеет проводить сети. Обновите его, без этого они не заработают.",
  "csqtt {a} on {node} can't carry networks, and no update of it will. Switch that server to csqtt 2.6: each of its devices then needs the app for it and a new link.": "csqtt {a} на {node} не умеет проводить сети, и обновление этого не изменит. Переключите сервер на csqtt 2.6: каждому его устройству понадобятся приложение для него и новая ссылка.",
  "The tunnel {addr} is not up on this router. Connect it, then copy the command from the panel again.": "Туннеля {addr} на этом роутере сейчас нет. Подключите его и скопируйте команду из панели ещё раз.",
  "Other connections are in the tunnel's firewall zone too, so nothing was changed. Give the tunnel a zone of its own, then run this again.": "В зоне межсетевого экрана вместе с туннелем есть и другие подключения, поэтому ничего не изменено. Выделите туннелю отдельную зону и запустите команду ещё раз.",
  "The device's server on {node} is stopped, so nothing reaches these networks until it runs again.": "Сервер этого устройства на {node} остановлен, поэтому до этих сетей ничего не доходит, пока он снова не запустится.",
  "waiting for the server": "ждёт сервер",
  "Its networks on {list} go through the WireGuard / AmneziaWG connection as soon as it is added: nobody reaches them until the device has connected with that config.": "Сети этого устройства на {list} пойдут через подключение WireGuard / AmneziaWG, как только вы его добавите: до них никто не достанет, пока устройство не подключится с этим конфигом.",
  "On this server it works only while the device's app connects in WireGuard mode, not in RAW.": "На этом сервере это работает, только пока приложение устройства подключается в режиме WireGuard, а не RAW.",
  "{node} reaches the device, but it didn't answer. A firewall on it may be blocking connections from the tunnel.": "Нода {node} достаёт до устройства, но оно не ответило. Возможно, его фаервол не пускает подключения из туннеля.",
  "{v2} doesn't carry networks, so those behind its devices can't be reached any more. Devices that have them: {n}.": "{v2} не проводит сети, поэтому сети за его устройствами станут недоступны. Устройств с сетями: {n}.",
  "The tunnel is not in the firewall, nothing was changed.": "Туннель в межсетевом экране не найден, ничего не изменено.",
  "The tunnel is already in the zone lan, nothing to change.": "Туннель уже в зоне lan, ничего менять не нужно.",
  "Done: the home network is open to the tunnel.": "Готово: домашняя сеть открыта для туннеля.",
  "On the router with csq-socks run one command over SSH. The server tells the router the rest by itself, and it needn't be repeated when the networks change.": "На роутере с csq-socks выполните по SSH одну команду. Остальное сервер сообщит роутеру сам, и при изменении сетей повторять её не нужно.",
  "Only the networks set in this device's Networks window are opened. To close them again: {cmd}.": "Откроются только сети, заданные в окне «Сети» этого устройства. Закрыть их снова: {cmd}.",
  "The router has to let connections from the tunnel into its home network. Where does the program that connects to this server run?": "Роутер должен пропускать соединения из туннеля в домашнюю сеть. Где работает программа, которая подключается к этому серверу?",
  "Network Rules → Firewall → IPv4 → Add rule: Interface: the tunnel's connection, Action “Permit”, Source and Destination “Any”, Protocol “IPV4”. Save. The tunnel blocks incoming traffic until it has this rule.": "Сетевые правила → Межсетевой экран → IPv4 → Добавить правило: «Интерфейс» — это подключение туннеля, «Действие» — «Разрешить», источник и назначение — «Любой», «Протокол» — «IPV4». Сохраните. Пока этого правила нет, туннель блокирует входящий трафик.",
  "Connect the router to this server first: the command appears here once it has an address.": "Сначала подключите роутер к этому серверу: команда появится здесь, когда у него будет адрес.",
  "Paste it on the router (OpenWrt 22.03 or newer) over SSH as it is, nothing needs changing.": "Вставьте на роутере (OpenWrt 22.03 или новее) по SSH целиком, менять ничего не нужно.",
  "It stays after a reboot.": "Настройка сохраняется после перезагрузки.",
  "The router carries these networks, traffic through it:": "Роутер проводит эти сети, трафик через него:",
  "Whether the router is set up can't be seen from here. “Connection test” shows whether traffic reaches the home network.": "Настроен ли роутер, отсюда не видно. Доходит ли трафик до домашней сети, покажет «Проверка связи».",
  "The device is connected, but nobody can reach its networks yet.": "Устройство подключено, но его сети пока никому не доступны.",
  "Only a router with OpenWrt and csq-socks 1.3.0 or newer can carry networks; a phone or a computer can't. If this is such a router, allow it once, as described below.": "Проводить сети может только роутер с OpenWrt и csq-socks 1.3.0 или новее, а телефон и компьютер не могут. Если это такой роутер, один раз разрешите ему, как описано ниже.",
  "waiting for the router": "ждёт роутер",
  "server ready": "сервер готов",
  "{by} already carries {a} on {node} — a network has one device per node.": "{a} на {node} уже проводит {by}: у сети одно устройство на ноду.",
  "{p} overlaps {a}, which this device already lists.": "{p} пересекается с {a}, которая уже есть у этого устройства.",
  "A device can front at most 8 networks.": "Одно устройство проводит не больше 8 сетей.",
  "This device is blocked or expired, so it carries nothing.": "Устройство заблокировано или его срок истёк — оно ничего не проводит.",
  "{node} installed the route and took it straight back out — it moved the path to {a}.": "{node}: маршрут поставлен и сразу снят — он менял путь до {a}.",
  "{node} already routes {p} through {a}, and leaves that route alone.": "{node}: {p} уже маршрутизируется через {a}, этот маршрут не трогаем.",
  "{node} couldn't check the route to {p} safely, so it didn't install it.": "{node}: не удалось безопасно проверить маршрут до {p}, он не поставлен.",
  // P3 evidence — the gateway as its node sees it, and the one thing operators don't know needs nothing
  "Devices on the same node already reach each other at their tunnel addresses — that needs nothing here.": "Устройства на одной ноде и так видят друг друга по туннельным адресам — для этого здесь ничего не нужно.",
  "{node} doesn't list this device yet.": "{node}: этого устройства пока нет в списке ноды.",
  "Networks this user can reach": "Сети, доступные этому пользователю",
  "Through {via}": "Через {via}",
  "not in this device's routing": "не в маршрутах устройства",
  "routing unknown": "маршруты неизвестны",
  "reachable": "доступна",
  "the node's local network": "локальная сеть ноды",
  "the node's local network, closed": "локальная сеть ноды, закрыта",
  "Worked out when this sheet opens. A device whose routing leaves a network out can be widened from its own settings.": "Рассчитано при открытии. Если сети нет в маршрутах устройства, её можно добавить в его собственных настройках.",
  "The device is connected — traffic through it:": "Устройство подключено, трафик через него:",
  "The device is offline, so nothing reaches these networks until it reconnects.": "Устройство не в сети — до переподключения в эти сети ничего не попадёт.",
  // P4 — the reachability test: the node sends one probe into the network through the device and says what came back
  "Test that the network answers — {node} sends it through this device:": "Проверка, что сеть отвечает: {node} отправит запрос через это устройство:",
  "an address on {p}": "адрес в {p}",
  "Address to test": "Адрес для проверки",
  "Port to connect to — leave empty to ping": "Порт для подключения; пусто — ping",
  "Test from the node": "Проверить с ноды",
  "testing…": "проверяем…",
  "Waiting for {node} to send it and report back — a few seconds.": "Ждём, пока {node} отправит запрос и сообщит результат, — несколько секунд.",
  "{addr} answered through {node} in {ms} ms.": "{addr} ответил через {node} за {ms} мс.",
  "That proves the path only if {addr} is a device on the network — this device's own address there answers even when it passes nothing on.": "Это доказывает путь, только если {addr} — устройство в самой сети: собственный адрес этого устройства там отвечает, даже когда оно ничего не пропускает дальше.",
  "{addr} answered through {node} in {ms} ms — port {port} is closed, but the network is reachable.": "{addr} ответил через {node} за {ms} мс: порт {port} закрыт, но сеть доступна.",
  "The device passed it on, and {from} replied that nothing is at {addr}. Check the address.": "Устройство передало запрос дальше, и {from} ответил, что по адресу {addr} никого нет. Проверьте адрес.",
  "The device passed it on, but nothing is at {addr}. Check the address.": "Устройство передало запрос дальше, но по адресу {addr} никого нет. Проверьте адрес.",
  "{node} sent it through the device, which is connected, and nothing came back. The device has to pass traffic on to its network and send the answers back — see “Set up the device's side”.": "{node}: запрос ушёл через устройство, оно подключено, но ответа нет. Устройство должно пропускать трафик в свою сеть и возвращать ответы — см. «Настройка на стороне устройства».",
  "Some devices ignore pings. If {addr} might, test a port it listens on.": "Некоторые устройства не отвечают на ping. Если {addr} из таких, проверьте порт, который он слушает.",
  "The device isn't connected to {node}, so nothing reaches {addr} through it.": "Устройство не подключено к {node}, поэтому через него до {addr} ничего не доходит.",
  "{node} doesn't carry this network, so nothing was sent.": "{node} не проводит эту сеть, запрос не отправлен.",
  "{node} would send {addr} out through {dev}, not through this device, so nothing was sent — clients on this interface can't reach it either.": "{node}: трафик к {addr} ушёл бы через {dev}, а не через это устройство, поэтому запрос не отправлен — клиенты этого интерфейса туда тоже не попадают.",
  "{node} has no route to {addr} yet, so nothing was sent.": "{node}: маршрута к {addr} пока нет, запрос не отправлен.",
  "{node} doesn't let this device carry {addr} yet, so nothing was sent. It catches up within a sync — test again in a moment.": "{node}: это устройство пока не допущено к {addr}, запрос не отправлен. Нода догонит за одну синхронизацию — проверьте ещё раз чуть позже.",
  "{node} isn't sending {addr} through this device, so it didn't test it.": "{node}: {addr} не направляется через это устройство, проверка не выполнена.",
  "{addr} is the network's own address or its broadcast — test a device on it.": "{addr} — адрес самой сети или широковещательный. Проверьте устройство в этой сети.",
  "{node} can't read its own address on this interface, so it had nothing to send from.": "{node}: не удалось прочитать собственный адрес на этом интерфейсе — отправлять не с чего.",
  "{node} took the test but never answered — it may run a version that can't test networks. Update it.": "{node}: запрос на проверку получен, но ответа так и не было — возможно, версия ноды не умеет проверять сети. Обновите ноду.",
  "{node} didn't pick up the test in time. Check it's online, then test again.": "{node}: нода не забрала проверку вовремя. Убедитесь, что она в сети, и проверьте ещё раз.",
  "{node} couldn't run the test: {detail}": "{node}: проверку выполнить не удалось: {detail}",
  "{node} couldn't run the test.": "{node}: проверку выполнить не удалось.",
  "{addr} isn't an IPv4 address.": "{addr} — не IPv4-адрес.",
  "A port is a number from 1 to 65535.": "Порт — это число от 1 до 65535.",
  "This device isn't on {node}.": "Этого устройства нет на {node}.",
  "{node} isn't syncing, so it can't run a test right now.": "{node} не синхронизируется, проверку сейчас не запустить.",
  // the networks endpoints' own errors — the SPA words every refusal token itself, so these reach a person only
  // through an API call the sheet does not make, or a token newer than the sheet
  "test refused: {v1}": "проверка отклонена: {v1}",
  "a test is already running on this node": "на этой ноде уже идёт проверка",
  "no such test": "такой проверки нет",
  "network refused": "сеть отклонена",
  "share refused": "настройки доступа не сохранены",
  "routes must be a list of CIDR strings": "routes должен быть списком строк CIDR",
  "{node} is already running a test — try again in a few seconds.": "{node} уже выполняет проверку — повторите через несколько секунд.",
  "{addr} is in {p}, which this device doesn't carry:": "{addr} входит в {p}, а эту сеть устройство не проводит:",
  "{addr} isn't in a network this device carries on {node}, so it can't be tested from there.": "{addr} не входит ни в одну сеть, которую это устройство проводит на {node}, поэтому проверить его оттуда нельзя.",
  "Couldn't start the test.": "Не удалось запустить проверку.",
  "Open ports": "Открытые порты",
  "Both": "Оба",
  "Address": "Адрес",
  "shared folders": "общие папки",
  "a database": "база данных",
  "remote desktop": "удалённый рабочий стол",
  "On the failover node {nodes} it is not open.": "На ноде-зеркале {nodes} он не открыт.",
  "On the failover node {nodes} it is open.": "На ноде-зеркале {nodes} он открыт.",
  "Closed: the device's interface on {node} is not running.": "Закрыт: интерфейс устройства на {node} не запущен.",
  "Closed: {node} can't reach {addr} through this device now. See Networks.": "Закрыт: нода {node} сейчас не достаёт до {addr} через это устройство. Смотрите «Сети».",
  "This device has several connections to {node}. Choose the one it uses: the port leads to that one only.": "У устройства несколько подключений к {node}. Выберите то, которым оно пользуется: порт ведёт только на него.",
  "The panel didn't answer. Check the connection and try again.": "Панель не ответила. Проверьте связь и попробуйте ещё раз.",
  "The panel didn't answer. The port may still be open.": "Панель не ответила. Возможно, порт ещё открыт.",
  "{node} isn't syncing: the port closes there once it does.": "Нода {node} не на связи: порт на ней закроется, когда она вернётся.",
  "The port closes once {node} syncs.": "Порт закроется, когда нода {node} выйдет на связь.",
  "It has open ports, and those let others in all the same: {list}.": "У него есть открытые порты, и через них по-прежнему заходят другие: {list}.",
  "Its open ports stay open and lead to this device whoever holds it: {list}.": "Открытые порты останутся и ведут на это устройство, у кого бы оно ни было: {list}.",
  "Open ports that stay closed until it's unblocked: {list}.": "Открытые порты, которые не работают до разблокировки: {list}.",
  "Open on the server to anyone on the internet.": "Открыт на ноде для кого угодно из интернета.",
  "Open on the server for {who}.": "Открыт на ноде для {who}.",
  "Closed: port {port} on {node} is used by {by}. Free it, and the port opens within a minute, or choose another.": "Закрыт: порт {port} на {node} занимает {by}. Освободите его, и порт откроется в течение минуты, или выберите другой.",
  "Closed: port {port} on {node} is used by another program. Free it, and the port opens within a minute, or choose another.": "Закрыт: порт {port} на {node} занимает другая программа. Освободите его, и порт откроется в течение минуты, или выберите другой.",
  "Closed: {node} couldn't open it. Its log says why.": "Закрыт: нода {node} не смогла его открыть. Причина — в её журнале.",
  "Closed while the device is blocked, expired or out of traffic.": "Закрыт: устройство заблокировано, его срок истёк или закончился трафик.",
  "Closed until the device connects: it gets its address then.": "Закрыт, пока устройство не подключится: адрес оно получает при подключении.",
  "Closed: the device has an address in each of two tunnels on {node}, and this version of WDTT can't say which one it is on. Update WDTT on {node}.": "Закрыт: у устройства на {node} адрес в каждом из двух туннелей, и эта версия WDTT не говорит, в каком оно сейчас. Обновите WDTT на {node}.",
  "This link is on several devices. The port leads to the one that has {ip} now.": "Эта ссылка стоит на нескольких устройствах. Порт ведёт на то, у которого сейчас адрес {ip}.",
  "Closed: this device doesn't carry {addr} on {node} now. See Networks.": "Закрыт: адрес {addr} сейчас не идёт через это устройство на {node}. Смотрите «Сети».",
  "Closed: port {port} on {node} already leads to {by}.": "Закрыт: порт {port} на {node} уже ведёт на {by}.",
  "{node} isn't syncing: until it does, the port stays there as it was, unless the server was restarted.": "Нода {node} не на связи: пока она не вернётся, порт на ней остаётся как был, если сервер не перезапускали.",
  "The port doesn't answer at {addrs}: it is open only on the addresses of the server's main network card.": "На {addrs} порт не отвечает: он открыт только на адресах основной сетевой карты ноды.",
  "The failover node {nodes} isn't syncing, so how the port stands there isn't known.": "Нода-зеркало {nodes} не на связи, поэтому неизвестно, открыт ли порт на ней.",
  "Closed: the connection this port led to was removed from {node}. Choose another one.": "Закрыт: подключение, на которое вёл порт, удалено с ноды {node}. Выберите другое.",
  "Closed: this entry is damaged. Close the port and open it again.": "Закрыт: запись повреждена. Закройте порт и откройте его заново.",
  "The panel didn't answer, so this may not be saved. Press Save again.": "Панель не ответила: возможно, изменение не сохранилось. Нажмите «Сохранить» ещё раз.",
  "{node} picks this up in a few seconds.": "Нода {node} подхватит это через несколько секунд.",
  "{v1} hasn't reported to this panel yet. Try again once it's online.": "Нода {v1} ещё не выходила на связь с этой панелью. Попробуйте, когда она будет онлайн.",
  "{v1} runs in Docker without host networking: Docker gives out its ports, so none can be opened from here.": "Нода {v1} работает в Docker без сети хоста: её портами распоряжается Docker, отсюда их не открыть.",
  "{v1} runs an older version that can't open ports. Update it.": "Нода {v1} работает на старой версии и открывать порты не умеет. Обновите её.",
  "port {port}": "порт {port}",
  "Open port": "Открыть порт",
  "A connection to a port of the server arrives at this device, or at an address in a network behind it. Whoever connects needs no VPN.": "Подключение на порт ноды приходит на это устройство или на адрес в сети за ним. Тому, кто подключается, VPN не нужен.",
  "Enter the address of the computer behind this device.": "Введите адрес компьютера за этим устройством.",
  "The port wasn't saved.": "Порт не сохранён.",
  "Close port {port}?": "Закрыть порт {port}?",
  "Close port": "Закрыть порт",
  "Connections open through it now are cut within a few seconds.": "Подключения, открытые через него сейчас, оборвутся за несколько секунд.",
  "Port closed.": "Порт закрыт.",
  "Port {port} · {node}": "Порт {port} · {node}",
  "Port on the server": "Порт на ноде",
  "Where it leads": "Куда ведёт",
  "Connection": "Подключение",
  "To this device": "На это устройство",
  "To an address behind it": "На адрес в сети за ним",
  "Port on the computer": "Порт на компьютере",
  "This device carries no network on {node}. Add one in Networks first.": "На {node} за этим устройством нет сетей. Сначала добавьте сеть в окне «Сети».",
  "Give the computer this address for good in its router, or one day the port leads to another device.": "Закрепите за компьютером этот адрес в роутере, иначе однажды порт приведёт на другое устройство.",
  "Who may connect": "Кто может подключаться",
  "Only these addresses": "Только эти адреса",
  "Anyone on the internet": "Кто угодно из интернета",
  "Port {port} is usually {what}.": "Порт {port} — обычно {what}.",
  "Programs all over the internet look for open ports and guess passwords. Let in only the addresses you need; another port number on the server doesn't protect.": "По всему интернету программы ищут открытые порты и подбирают пароли. Впустите только нужные адреса; другой номер порта на ноде не защищает.",
  "IPv4 addresses or networks, separated by commas: the public address of the place they connect from.": "IPv4-адреса или сети через запятую: внешний адрес места, откуда подключаются.",
  "The computer sees the connection coming from the server, not the visitor's own address. If the hosting has a firewall of its own, open the port there too: the panel can't. IPv4 only.": "Компьютер увидит подключение от ноды, а не настоящий адрес гостя. Если у хостинга есть свой фаервол, откройте порт и там: панель этого не может. Только IPv4.",
  "{addr}:{port} answered through {node}.": "{addr}:{port} ответил через {node}.",
  "{addr} answered a ping through {node}. A UDP port itself can't be tested.": "{addr} ответил на пинг через {node}. Сам UDP-порт проверить нельзя.",
  "{node} reaches {addr}, but nothing there listens on port {port}. Start the program, or correct the port.": "Нода {node} достаёт до {addr}, но порт {port} там никто не слушает. Запустите программу или исправьте порт.",
  "{node} sent it through the device, which is connected, and {addr} didn't answer. Most often the router doesn't let connections from the tunnel into its network: a Keenetic needs a “Permit” rule for this connection.": "Нода {node} отправила запрос через устройство, оно на связи, но {addr} не ответил. Чаще всего роутер не пускает подключения из туннеля в свою сеть: в Keenetic для этого подключения нужно правило «Разрешить».",
  "{node} reaches the device, but it didn't answer. A firewall on it may be blocking connections from the tunnel, or AllowedIPs in its config leave out the tunnel's network {sub}.": "Нода {node} достаёт до устройства, но оно не ответило. Возможно, его фаервол не пускает подключения из туннеля или в AllowedIPs его конфига нет сети туннеля {sub}.",
  "This tests the way from the server to the computer. To check the rest, connect to {at} from outside.": "Проверяется путь от ноды до компьютера. Чтобы проверить остальное, подключитесь к {at} снаружи.",
  "Open ports that close with this: {list}.": "Вместе с этим закроются открытые порты: {list}.",
  "Tested an open port": "Проверен открытый порт",
  "Opened a port": "Открыт порт",
  "Changed an open port": "Изменён открытый порт",
  "Closed a port": "Закрыт порт",
  "the port that leads to {v1}": "порт, ведущий на {v1}",
  "Choose a server this device is on.": "Выберите ноду, на которой есть это устройство.",
  "Port: a whole number from 1 to 65535.": "Порт: целое число от 1 до 65535.",
  "Choose TCP, UDP or both.": "Выберите TCP, UDP или оба.",
  "{v1} isn't an IPv4 address in a network behind this device that {v2} carries.": "{v1} — не IPv4-адрес в сети за этим устройством, которую ведёт {v2}.",
  "{v1} is the network's own address or its broadcast. Enter the address of a computer on it.": "{v1} — адрес самой сети или широковещательный. Введите адрес компьютера в ней.",
  "Say who may connect: enter addresses, or choose anyone.": "Укажите, кто может подключаться: введите адреса или выберите «Кто угодно».",
  "“{v1}” isn't an IPv4 address or network.": "«{v1}» — не IPv4-адрес и не сеть.",
  "At most {v1} addresses on one port.": "Не больше {v1} адресов на один порт.",
  "At most {v1} ports on one device.": "Не больше {v1} портов на одно устройство.",
  "Port 53 can't be opened: an open one is used to attack other networks.": "Порт 53 открыть нельзя: через открытый атакуют чужие сети.",
  "Port 80 on {v1} is the panel's: its certificates are renewed through it.": "Порт 80 на {v1} нужен панели: через него продлеваются её сертификаты.",
  "Port {v1} on {v2} already leads to {v3}.": "Порт {v1} на {v2} уже ведёт на {v3}.",
  "Port {v1} on {v2} is used by {v3}. Choose another port.": "Порт {v1} на {v2} занимает {v3}. Выберите другой порт.",
  "the panel": "панель",
  "the subscription page": "страница подписок",
  "the relay": "релей",
  "Closed: port {port} on {node} is used by {by}. Choose another port.": "Закрыт: порт {port} на {node} занимает {by}. Выберите другой порт.",
  "This port was changed or closed meanwhile. Open the device again to see the latest.": "Этот порт тем временем изменили или закрыли. Откройте устройство заново, чтобы увидеть, как сейчас.",
  "The panel no longer has that test — run it again.": "Этой проверки в панели уже нет — запустите её снова.",
  "Tested a network": "Проверена доступность сети",
  // budget-ok: notice, wraps
  "This device's config for {node} sends no keepalive, so {node} loses its session when the device goes quiet — and these networks with it. Set a keepalive on that connection.":
    "Конфиг этого устройства для {node} не шлёт keepalive: когда устройство затихает, {node} теряет сессию, а с ней и эти сети. Задайте keepalive для этого подключения.",
  // the node's own local network (P2) — a disclosure on the node page, with the switch that closes it
  "Local network": "Локальная сеть",
  "Clients can reach it": "Клиентам доступна",
  "Keep this node's clients off its local network": "Закрыть локальную сеть ноды от её клиентов",
  "Let this node's clients reach its local network": "Открыть локальную сеть ноды её клиентам",
  "Clients of this node can reach its local network again.": "Клиентам ноды снова доступна её локальная сеть.",
  "Clients of this node are now kept off its local network.": "Локальная сеть ноды закрыта от её клиентов.",
  "This node runs a version that can't close its local network — update it. Until then its clients still reach it.": "Версия ноды не умеет закрывать локальную сеть — обновите ноду. Пока клиенты по-прежнему в неё попадают.",
  "Waiting for the node to close it.": "Ждём, пока нода её закроет.",
  "Closed on the node.": "Закрыто на ноде.",
  "The node couldn't read its own addresses, so it left the block as it was.": "Нода не смогла прочитать свои адреса и оставила блокировку как была.",
  "The node couldn't close it, so its clients still reach it: {why}": "Нода не смогла её закрыть, клиенты по-прежнему в неё попадают: {why}",
  // budget-ok: panel body, wraps
  "Clients of this node can reach the private network it sits on — every device on it, not only this node — and so can clients of other nodes whose traffic leaves through this one. A client whose traffic this node sends on to another node reaches that node's network instead. Nobody set this up: it is what routing does when the node's local network is also its way out.":
    "Клиенты этой ноды попадают в частную сеть, в которой она стоит, — на любое устройство в ней, а не только на саму ноду, — как и клиенты других нод, чей трафик выходит через эту. Клиент, чей трафик эта нода отправляет дальше на другую ноду, попадает в сеть той ноды. Этого никто не настраивал: так работает маршрутизация, когда локальная сеть ноды — это и её выход в интернет.",
  "Clients of this node, and of other nodes whose traffic leaves through it, are kept off the private network it sits on. They still reach the internet and this node itself.":
    "Клиенты этой ноды и других нод, чей трафик выходит через неё, не попадают в частную сеть, в которой она стоит. Интернет и сама нода им по-прежнему доступны.",

  // ── geo providers: what turning one off actually costs (§6.4) ──
  // Reads on the row itself, in the same quiet register as «обновлён 3 ч назад» beside it. Both counts are
  // prepositional: «в 3 правилах на 2 интерфейсах» — see the prep| forms in PLURALS.
  "used by {v1} on {v2}": "используется в {v1} на {v2}",
  "Rules on your interfaces that route one of this provider's lists":
    "Правила на ваших интерфейсах, которые маршрутизируют один из списков этого источника",
  "Turn off {v1}?": "Выключить {v1}?",
  "Turn it off": "Выключить",
  // «перестанут маршрутизировать», not «отключатся»: the rules are still there and still say what they said —
  // the node simply stops being given the list they name, which is the thing the operator has to picture.
  "*{v1}* is used by {v2} on {v3}. Turning it off hides its lists and stops those rules routing on every node — the rules themselves stay, and start working again when you turn it back on. Nothing reaches the fleet until you save.":
    "*{v1}* используется в {v2} на {v3}. После выключения его списки скрываются, и на всех нодах эти правила перестают маршрутизировать — сами правила остаются и снова заработают, когда вы включите источник обратно. До сохранения на ноды ничего не уходит.",
  // ── geo providers: a download you can get out of (§6.3) ──
  // budget-ok: toast, wraps
  "Couldn't cancel": "Не удалось отменить",
  "Fetching this provider's catalog — cancel to stop waiting": "Каталог источника скачивается — нажмите «Отмена», чтобы не ждать",
  "Reading this provider's file list from GitHub. Its lists become searchable when it lands; nothing is routed yet.":
    "Панель читает список файлов этого источника с GitHub. Как только он придёт, его списки появятся в поиске; маршрутизировать пока нечего.",
  // The number is the point: GitHub answers 60 requests an hour without an account, and once you are over it a
  // single fetch can sit for minutes. Saying so is what makes Cancel look like a sane thing to press.
  "GitHub allows 60 requests an hour without an account, and a fetch inside that window can sit for a couple of minutes. Cancelling stops the wait and turns the provider off — the request itself finishes on its own and its result is thrown away.":
    "GitHub без учётной записи отвечает на 60 запросов в час, и запрос, попавший в исчерпанное окно, может висеть пару минут. Отмена прекращает ожидание и выключает источник: сам запрос дойдёт до конца сам по себе, а его результат будет отброшен.",
  // ── the routing rule builder's field (docs/ROUTING-RULE-BUILDER-PLAN.md §3) ──
  // The kind label sits in a chip beside the value and has to fit there, so each is one short word. They name
  // what the operator WROTE, not the matcher underneath — «сайт», not «суффикс».
  "kind|site": "сайт",
  "kind|zone": "зона",
  "kind|name": "имя",
  "kind|contains": "внутри",
  "kind|starts with": "начало",
  "kind|ends with": "конец",
  "kind|IP range": "диапазон IP",
  "kind|network": "сеть",
  "{v1} and every name under it — www.{v1}, mail.{v1}…": "{v1} и всё, что под ним — www.{v1}, mail.{v1}…",
  "Every address ending in {v1} — millions of sites": "Любой адрес, оканчивающийся на {v1} — миллионы сайтов",
  "Any address whose first part is {v1} — {v1}.com, {v1}.ru, {v1}.de": "Любой адрес, у которого первая часть — {v1}: {v1}.com, {v1}.ru, {v1}.de",
  "Any address with {v1} as one of its parts": "Любой адрес, в котором {v1} — одна из частей",
  "Any address with {v1} anywhere in it — also matches not{v1}.com": "Любой адрес, где {v1} встречается где угодно — в том числе not{v1}.com",
  "Any address whose text starts with {v1} — also matches {v1}mail.com": "Любой адрес, текст которого начинается на {v1} — в том числе {v1}mail.com",
  "Any address whose text ends with {v1} — also matches not{v1}": "Любой адрес, текст которого оканчивается на {v1} — в том числе not{v1}",
  "One address": "Один адрес",
  "{v1} addresses": "Адресов: {v1}",
  "All IP ranges announced by {v1}": "Все IP-диапазоны, анонсируемые {v1}",
  // A bare label is never guessed for the operator — the whole point is that «ru» and «*.ru» differ by six
  // orders of magnitude. The sentence shows the syntax instead of applying it.
  "Did you mean the whole .{v1} zone? Write *.{v1}.": "Имеется в виду вся зона .{v1}? Тогда пишите *.{v1}.",
  "That isn't a valid IP address or range.": "Это не IP-адрес и не диапазон.",
  "That isn't a valid web address.": "Это не веб-адрес.",
  "{v1} this engine can't match at all — switch this node's mode, or route them from a node that can": "{v1} этот движок вообще не сопоставляет — смените режим этой ноды или ведите их через другую",
  "A * goes at the start or the end of a name, not in the middle.": "Звёздочка ставится в начале или в конце имени, но не в середине.",
  "Put one name between the stars, not a dotted address.": "Между звёздочками ставится одно имя, а не адрес с точками.",
  "A partial-word match can't be written in non-Latin letters — names travel already encoded.":
    "Совпадение по части слова нельзя записать не латиницей — имена передаются уже в кодированном виде.",
  // Не «слишком короткий фрагмент», а что из этого выйдет: «*ru*» читается как «российские сайты», а
  // ловит ruble.com и truecaller.com. Показываем последствие, а не правило.
  "Too short to match on — under {v1} characters this catches names that have nothing to do with what you meant.":
    "Слишком короткий фрагмент: меньше {v1} символов — и под него попадут имена, не имеющие отношения к тому, что вы имели в виду.",
  "Only {v1} long — a short fragment turns up inside names that have nothing to do with it.":
    "Всего {v1} — короткий фрагмент встречается внутри имён, не имеющих к нему отношения.",
  "That isn't an address, IP range or AS number.": "Это не адрес, не диапазон IP и не номер AS.",
  "This panel doesn't route this kind of address yet — it's classified and stored, but no node can match it.":
    "Панель пока не маршрутизирует такие адреса — запись разбирается и сохраняется, но сопоставить её не может ни одна нода.",
  "No engine on this node routes this kind yet — {v1} does.":
    "Движок этой ноды пока не маршрутизирует такие адреса — а «{v1}» умеет.",
  "Switched off for this node in Settings ▸ Routing & Blocking.": "Отключён для этой ноды в «Настройки ▸ Маршрутизация».",
  "This list's provider is switched off — turn it back on in Settings ▸ Geo data providers.":
    "Источник этого списка выключен — включите его в «Настройки ▸ Провайдеры гео-данных».",
  "Stored and matched as {v1}.": "Хранится и сопоставляется как {v1}.",
  "{v1} matches by IP only — this needs a host layer.": "{v1} сопоставляет только по IP — здесь нужен слой доменов.",
  "{v1} only asks whether some text appears somewhere in a name — it never learns WHERE, so it can't anchor to a beginning, an ending or a label.": "{v1} лишь проверяет, встречается ли текст где-то в имени, и не узнаёт ГДЕ, — поэтому не может привязаться ни к началу, ни к окончанию, ни к части имени.",
  "{v1} matches a whole name and everything under it — never a single label on its own, and never part of a name.": "{v1} сопоставляет имя целиком и всё, что под ним, — но не отдельную часть имени саму по себе и не фрагмент имени.",
  "Not a valid address, IP range or AS number.": "Не адрес, не диапазон IP и не номер AS.",
  "empty": "пусто",
  "The panel is fetching this list now — it routes as soon as it lands.": "Панель как раз скачивает этот список — он заработает сразу после загрузки.",
  "preparing…": "готовится…",
  "The panel hasn't fetched this list yet. The rule saves either way and routes as soon as it lands — click to ask again.":
    "Панель ещё не скачала этот список. Правило всё равно сохранится и заработает сразу после загрузки — нажмите, чтобы запросить снова.",
  "not ready": "не готов",
  // budget-ok: title, no layout
  "On this node it is matched as text anywhere in the name.": "На этой ноде сопоставляется как текст в любом месте имени.",
  "Custom": "Свой",
  "Switch this node to {v1}": "Переключить эту ноду на {v1}",
  // budget-ok: aria-live, never rendered
  "Added {v1}": "Добавлено: {v1}",
  "Already in this rule.": "Уже есть в этом правиле.",
  "{v1} was not added": "{v1} не добавлено",
  "Removed {v1}": "Удалено: {v1}",
  "Your lists": "Ваши списки",
  // budget-ok: aria-live, never rendered
  "{v1} added, {v2} left to fix": "Добавлено: {v1}, осталось исправить: {v2}",
  "+{v1} more": "ещё {v1}",
  "show fewer": "свернуть",
  "add another…": "добавить ещё…",
  "Search a service, or type an address, IP range or AS number…": "Найдите сервис или впишите адрес, диапазон IP либо номер AS…",
  "An estimate from what the panel has resolved so far. The node's own report is the authority once it syncs.":
    "Оценка по тому, что панель успела развернуть. После синхронизации точные цифры даёт сама нода.",
  "Try a service name like *YouTube*, or type an address, IP range or AS number.":
    "Впишите название сервиса, например *YouTube*, либо адрес, диапазон IP или номер AS.",
  "Use what you typed": "Взять то, что вписано",
  // budget-ok: centred in a full-width popover
  "Keep typing to search the provider catalog.": "Продолжайте вводить — поиск пойдёт по каталогу источников.",
  "Type a service name, an address, an IP range or an AS number.": "Впишите название сервиса, адрес, диапазон IP или номер AS.",
  // the same two invitations in a CUSTOM LIST, which has no catalog to search — offering to find a
  // service there points at something that is not on the screen
  "Type an address, IP range, AS number or pattern.": "Впишите адрес, диапазон IP, номер AS или шаблон.",
  "Address, IP range, AS number or pattern…": "Адрес, диапазон IP, номер AS или шаблон…",
  "Switch {v1} to {v2}?": "Переключить {v1} на {v2}?",
  // budget-ok: sheet-footer button, sizes to content
  "Switch mode": "Переключить режим",
  "This reprovisions the node so it can match by hostname. IP rules keep working, and the rule changes you have open stay open — save them afterwards.":
    "Нода будет перенастроена, чтобы сопоставлять по именам. Правила по IP продолжат работать, а открытые правки правил никуда не денутся — сохраните их после этого.",
  // budget-ok: toast, wraps
  "Switched to {v1} — save to apply your rules.": "Переключено на {v1} — сохраните, чтобы применить правила.",
  "Nothing on any node has ever read a stored TLD rule. It is kept exactly as written until the migration converts it.":
    "Сохранённое правило по TLD не читала ещё ни одна нода. Оно хранится ровно так, как записано, пока миграция его не преобразует.",
  "A legacy TLD rule — kept as written, and it has never routed anything.":
    "Старое правило по TLD — хранится как записано и ещё ничего не маршрутизировало.",
  "Stored as written — this rule is kept exactly as it is.": "Хранится как записано — это правило остаётся ровно таким.",
  "already sent somewhere else above: {toks}": "выше уже отправлено в другое место: {toks}",
  "a more specific rule below wins these hosts: {toks}": "ниже есть более точное правило — эти адреса забирает оно: {toks}",
  "a more specific rule below wins these hosts for the people it names: {toks}": "ниже есть более точное правило для выбранных людей — у них эти адреса забирает оно: {toks}",
  "No rules yet. Add a rule to send some destinations through another node, or set *Everything else* to channel everything.":
    "Правил пока нет. Добавьте правило, чтобы отправить часть назначений через другую ноду, или укажите в *Всё остальное*, куда идёт весь трафик.",
  "No rules yet. Add a rule to send some destinations out a device on this node or block them, or set *Everything else* to say where the rest goes.":
    "Правил пока нет. Добавьте правило, чтобы выпустить часть назначений через устройство на этой ноде или заблокировать их, или укажите в *Всё остальное*, куда идёт остальной трафик.",
  // The egress option used to be named after the mechanism ("умная маршрутизация"); this names the outcome.
  "Routing (smart cascade)": "Маршрутизация (умный каскад)",
  "A rule needs at least one service, address or IP range.": "В правиле нужен хотя бы один сервис, адрес или диапазон IP.",
  // Type-to-confirm tokens. Localised on purpose: the friction is meant to be a phrase the operator reads
  // and retypes, which a Latin string on a Russian panel is not. Uppercase, and distinct from each other.
  "token|RESET LEARNED": "СБРОС ОБУЧЕННЫХ",
  "token|RESET ALL": "СБРОС ВСЕГО",
  "Ports blocked": "Блок по портам",
  "Filtering *{v1}* across *{v2}*": "Фильтруется *{v1}* на *{v2}*",
  "Filtering *{v1}*": "Фильтруется *{v1}*",
  "Mechanism blocking across *{v1}*": "Блокировка по механизмам на *{v1}*",
  "Torrents": "Торренты",
  "Spam / SMTP": "Спам / SMTP",
  "Mining": "Майнинг",
  // ── blocking a server could not load (Overview): the names in the middle of a sentence are lower-case in Russian ──
  "mid|Torrents": "торренты",
  "mid|Spam / SMTP": "спам / SMTP",
  "mid|Port scans": "сканы портов",
  "mid|Content filters": "фильтры содержимого",
  "*{v1}*: {v2} not working": "*{v1}*, не работает: {v2}",
  "*{v1}*: blocking is not working ({v2})": "*{v1}*: не работает блокировка ({v2})",
  "*{v1}*: the last change to blocking did not load ({v2})": "*{v1}*: не загрузилось последнее изменение блокировки ({v2})",
  "the server did not load the rules": "сервер не загрузил правила",
  "the earlier rules still work": "прежние правила продолжают работать",
  "Blocking on {v1}": "Блокировка на {v1}",
  "Open server": "Открыть сервер",
  "Not working: {v1}": "Не работает: {v1}",
  "This server could not load these rules, so this traffic is not blocked right now.": "Сервер не смог загрузить эти правила, поэтому такой трафик сейчас не блокируется.",
  "The last change did not load: {v1}": "Не загрузилось последнее изменение: {v1}",
  "The earlier rules keep working. The new settings are not in force on this server yet.": "Прежние правила продолжают работать. Новые настройки на этом сервере пока не действуют.",
  "What to do": "Что делать",
  "Install the system updates on this server. One known cause is an outdated nftables. On Ubuntu and Debian:": "Установите системные обновления на этом сервере. Одна из известных причин — устаревший nftables. На Ubuntu и Debian:",
  "This server runs in Docker and takes nftables from its image, so updating the machine itself does not help. If the server's page offers an update, install it.": "Сервер работает в Docker и берёт nftables из своего образа, поэтому обновления самой машины тут не помогут. Если на странице сервера есть обновление, установите его.",
  "Nothing else to press: the server tries again every minute, and this warning goes away by itself once the rules load.": "Больше ничего нажимать не нужно: сервер пробует снова каждую минуту, и предупреждение исчезнет само, когда правила загрузятся.",
  "If it is still here after the updates, the server's own answer says why:": "Если после обновления оно осталось, причину подскажет ответ сервера:",
  "If there is no update, or it did not help, the server's own answer says why:": "Если обновления нет или оно не помогло, причину подскажет ответ сервера:",
  "{v1}, {v2}": "{v1}, {v2}",
  "{v1}, {v2}, {v3}": "{v1}, {v2}, {v3}",
  "{v1}: this blocking is not working on this node — its rules did not load ({v2})": "{v1}: эта блокировка на ноде не работает — её правила не загрузились ({v2})",
  "{v1}: the last change did not load on this node ({v2}) — the earlier rules stay": "{v1}: последнее изменение на ноде не загрузилось ({v2}) — действуют прежние правила",
  "Each row is a round trip measured from that node, so both cross the link in both directions — a difference between them is two samples of the same link, not a direction.": "Каждая строка — это круговая задержка, измеренная с этой ноды, поэтому обе проходят связь в обе стороны: разница между ними — это два замера одной и той же связи, а не две стороны.",
  // ── datapath (relay) ──
  "This leg is losing *{v1}%* right now — that is the case for Relay.": "Связь сейчас теряет *{v1}%* — это как раз случай для Релея.",
  "This leg is clean right now — *Forward* is the cheaper choice.": "Связь сейчас чистая — *Транзит* дешевле.",
  "Phrase copied": "Фраза скопирована",
  "csqtt server": "Сервер csqtt",
  // ── shared VK call-link pool ──
  "Remove every link in the pool?": "Удалить все ссылки из пула?",
  "REMOVE ALL": "УДАЛИТЬ ВСЁ",
  "Remove them all": "Удалить все",
  "The whole pool is removed ({v1}). Anyone holding one is left without it, and there is nothing left to hand out — new users get no link until you add one.": "Удаляется весь пул ({v1}). Те, у кого они были, останутся без ссылки, и выдавать станет нечего — новые пользователи не получат ничего, пока вы не добавите ссылку.",
  "Remove all": "Удалить все",
  "Links handed out to users, *least-used first* — a new user gets them automatically, and you can give anyone more from the pool in their *Manage* view.": "Ссылки раздаются пользователям, *сначала самые свободные*: новый пользователь получает их автоматически, а выдать ещё можно в его разделе *Управление*.",
  "{v1} in use": "{v1} в работе",
  "held by {v1}": "у {v1}",
  "Sort by when it was added": "Сортировать по дате добавления",
  "Sort by how many users hold it": "Сортировать по числу пользователей",
  "Sort by alive or dead": "Сортировать по статусу",
  "Added {v1}.": "Добавлено {v1}.",
  "Removed {v1}.": "Удалено {v1}.",
  "Add links": "Добавить",
  "{v1} ready to add": "{v1} к добавлению",
  "Paste one or many.": "Одну или больше.",
  "When it was added": "Когда добавлена",
  "Remove every dead link?": "Удалить все мёртвые ссылки?",
  "Remove them": "Удалить",
  "The {v1} in the pool marked dead will be removed, and anyone still holding one moves to a live link.": "{v1} в пуле, отмеченные мёртвыми, будут удалены, а те, у кого они ещё остались, перейдут на живую.",
  "Remove dead ({v1})": "Удалить мёртвые ({v1})",
  "View all ({v1})": "Показать все ({v1})",
  "View": "Открыть",
  "{v1} — moved {v2} to another link.": "{v1} {v2} переведено на другую ссылку.",
  "Link updated.": "Обновлена.",
  "Link added.": "Добавлена.",
  "Marked alive.": "Живая.",
  "Marked dead.": "Мёртвая.",
  "Link removed.": "Удалена.",
  "Save this link (or press Enter)": "Сохранить ссылку (или нажмите Enter)",
  "Mark as alive — hand it out again": "Отметить живой — снова выдавать",
  "Mark as dead — stop handing it out and move its users off": "Отметить мёртвой — перестать выдавать и перевести её пользователей",
  "Reopen the pool and try again.": "Откройте пул заново и попробуйте ещё раз.",
  "Apps differ: some use every link, some only the first few, some only the primary — the star sets which comes first.": "Приложения ведут себя по-разному: одни берут все ссылки, другие только первые несколько, третьи только основную — звезда задаёт, какая идёт первой.",
  "The pool changed somewhere else while you were editing. Reopen it and redo your change.": "Пул изменили в другом месте, пока вы правили. Откройте заново и повторите изменение.",
  "The primary link — single-link apps use this one": "Основная ссылка — её берут приложения с одной ссылкой",
  "From the shared pool — change it in Settings → Turn proxies, or remove it here": "Из общего пула — измените её в «Настройки → Turn-прокси» или уберите здесь",
  "{v1} is already in the pool.": "{v1} уже есть в пуле.",
  "No unused link left in the pool.": "В пуле не осталось свободных ссылок.",
  "Couldn't add a link from the pool": "Не удалось добавить ссылку из пула",
  "Added a link from the pool.": "Ссылка из пула добавлена.",
  "Saved {v1}.": "Готово: {v1}.",
  "Give this user one more link from the shared pool": "Выдать этому пользователю ещё одну ссылку из общего пула",
  "No unused link left in the shared pool": "В общем пуле не осталось свободных ссылок",
  "Add from pool": "Добавить из пула",
  "Couldn't save the VK pool": "Не удалось сохранить пул ссылок",
  "Users holding this link": "Пользователей с этой ссылкой",
  "Remove from the pool": "Убрать из пула",
  "The pool is empty — add links and new users will get them automatically.": "Пул пуст — добавьте ссылки, и новые пользователи будут получать их автоматически.",
  "Links per new user": "Ссылок новому пользователю",
  "The pool is empty.": "Пул пуст.",
  "Links handed out to users, *least-used first* — from the pool in their *Manage* view. New users get none automatically while the setting below is 0.": "Ссылки раздаются пользователям, *сначала самые свободные* — из пула в их разделе *Управление*. Пока настройка ниже равна 0, новые пользователи ничего не получают автоматически.",
  "Between 0 and {v1}.": "От 0 до {v1}.",
  "The same link is in the pool twice.": "Эта ссылка добавлена в пул дважды.",
  "No live links left — anyone who held a pool link has lost it. A working link you add goes to new users; give it to the others with Add from pool in their Manage view.": "Живых ссылок не осталось — все, у кого была ссылка из пула, её лишились. Добавленную рабочую ссылку получат новые пользователи; остальным выдайте её кнопкой «Добавить из пула» в их окне «Править».",
  "No live links left — anyone who held a pool link has lost it. Once you add a working link, give it to them with Add from pool in their Manage view.": "Живых ссылок не осталось — все, у кого была ссылка из пула, её лишились. Когда добавите рабочую ссылку, выдайте её кнопкой «Добавить из пула» в их окне «Править».",
  // ── time ──────────────────────────────────────────────────────────────────────────────────────
  // "just now" is a moment, not a duration: "только что" is the natural form.
  "just now": "только что",
  // 1 char over the character budget, kept deliberately: .when is a flex-positioned monospace slot with
  // room to its left, and dropping "назад" would make an elapsed time read as a duration. Visually checked.
  // budget-ok: .when is a flex slot with room to its left, measured
  "{n}m ago": "{n} мин назад",
  "{n}h ago": "{n} ч назад",
  "{n}d ago": "{n} д назад",
  // Compact unit suffixes that sit tight against a number in dense tables (5s, 12m). Russian keeps the
  // same one-letter density: с/м/ч/д. Context-prefixed because bare "s"/"m" mean other things elsewhere.
  "{v1} active": "активных: {v1}",
  " · mean {v1}%": " · среднее {v1}%",
  "unit|s": "с",
  "unit|m": "м",
  "unit|h": "ч",
  "unit|d": "д",

  // ── connectivity-field validation ──────────────────────────────────────────────────────────────
  "Comma-separated CIDRs, e.g. 0.0.0.0/0, ::/0": "CIDR через запятую, например 0.0.0.0/0, ::/0",
  "Required (use 0.0.0.0/0, ::/0 for full tunnel).": "Обязательно (полный туннель: 0.0.0.0/0, ::/0).",
  "Each DNS must be a valid IP.": "Каждый DNS — корректный IP.",
  "MTU must be a number 1280–9200.": "MTU — число от 1280 до 9200.",
  "Keepalive must be 0–65535.": "Keepalive — от 0 до 65535.",

  // ── ports and interfaces (js/model.js) ─────────────────────────────────────────────────────────
  "Port must be a number.": "Порт — это число.",
  "Port must be between 1 and 65535.": "Порт — от 1 до 65535.",
  // The holder is spliced into the sentence below, so it is translated in the INSTRUMENTAL case —
  // "занят чем?". This is why the sentence is one interpolated string and not three concatenated
  // fragments: Russian needs the case, and a fragment cannot carry one.
  "Port {port} is already used by {holder} on this node.": "Порт {port} на этой ноде уже занят: {holder}.",
  "a turn-proxy": "turn-прокси",
  "a WDTT proxy": "WDTT-прокси",
  "a pending interface": "создаваемый интерфейс",
  " (WDTT)": " (WDTT)",
  " (WDTT internal WG)": " (внутр. WG WDTT)",
  "{v1} (WDTT internal WG)": "{v1} (внутр. WG WDTT)",
  "RAW-IP (reserved)": "RAW-IP (зарезервирован)",
  // ── a transfer's keys (docs/TRANSFER-KEYS-PLAN.md): the sending panel's pre-flight, the receiving panel's take-over
  "Users' encryption keys — sealed for the other panel's vault; it takes them over by itself once its vault is open":
    "Ключи шифрования пользователей — запечатываются для хранилища другой панели; она примет их сама, как только там откроют хранилище",
  "Over plain HTTP these users' encryption keys don't go — their stored configs open on the other panel only once you paste this panel's encryption key there":
    "По простому HTTP ключи шифрования этих пользователей не передаются — их сохранённые конфиги откроются на другой панели, только когда вы вставите туда ключ шифрования этой панели",
  "These users' encryption keys can't go yet: the other panel's Encryption Vault isn't set up, or hasn't been unlocked there since its update. Unlock it there and check again — otherwise their stored configs open there only once you paste this panel's encryption key there":
    "Ключи шифрования этих пользователей пока не переедут: хранилище шифрования другой панели не настроено или ещё не открывалось там после обновления. Откройте его там и проверьте снова — иначе их сохранённые конфиги откроются там, только когда вы вставите туда ключ шифрования этой панели",
  "These users' encryption keys can't go yet: the other panel is older. Update it and check again — otherwise their stored configs open there only once you paste this panel's encryption key there":
    "Ключи шифрования этих пользователей пока не переедут: другая панель старее. Обновите её и проверьте снова — иначе их сохранённые конфиги откроются там, только когда вы вставите туда ключ шифрования этой панели",
  "unassigned devices": "неназначенные устройства",
  "Unlock to send the users' keys": "Откройте хранилище, чтобы передать ключи пользователей",
  "The encryption keys of {v1} on this node are sealed for the other panel right here, in this browser — this panel's vault key goes nowhere. The vault has to be open for that.":
    "Ключи шифрования пользователей этой ноды ({v1}) запечатываются для другой панели прямо здесь, в этом браузере, — ключ хранилища этой панели никуда не уходит. Для этого хранилище должно быть открыто.",
  "the node moves and nothing changes for its users, but the other panel won't open their stored configs until you paste this panel's encryption key there.":
    "нода переедет и у пользователей всё продолжит работать, но другая панель не откроет их сохранённые конфиги, пока вы не вставите туда ключ шифрования этой панели.",
  "users' keys travel to another panel only over HTTPS — transfer without them, and take them over on that panel with this panel's encryption key":
    "ключи пользователей передаются другой панели только по HTTPS — передайте без них и примите их на той панели ключом шифрования этой панели",
  "the other panel's encryption vault changed since the check — check the other panel again":
    "хранилище шифрования другой панели изменилось после проверки — проверьте другую панель снова",
  "users' keys travel to another panel only when its certificate is publicly trusted — transfer without them, and take them over on that panel with this panel's encryption key":
    "ключи пользователей передаются другой панели, только если её сертификат публично доверенный, — передайте без них и примите их на той панели ключом шифрования этой панели",
  "The other panel's certificate is self-signed, so these users' encryption keys don't go — their stored configs open there only once you paste this panel's encryption key there":
    "Сертификат другой панели самоподписанный, поэтому ключи шифрования этих пользователей не передаются — их сохранённые конфиги откроются там, только когда вы вставите туда ключ шифрования этой панели",
  "Couldn't read the users' keys just now — try again in a moment.": "Сейчас не удалось прочитать ключи пользователей — попробуйте ещё раз чуть позже.",
  "Took over more users' encryption keys": "Приняты ключи шифрования остальных пользователей",
  "the unassigned devices' encryption key is still sealed by the panel they came from — take it over on the Users screen":
    "ключ шифрования неназначенных устройств всё ещё запечатан панелью, с которой они пришли, — примите его на экране «Пользователи»",
  "Took over a user's encryption key": "Принят ключ шифрования пользователя",
  "Took over the encryption keys of {v1}.": "Приняты ключи шифрования: {v1}.",
  "from|another panel": "другой панели",
  "its user's encryption key is still sealed by the panel it came from — take it over on the Users screen":
    "ключ шифрования его пользователя всё ещё запечатан панелью, с которой он пришёл, — примите его на экране «Пользователи»",
  "That key doesn't open these users' keys — it needs the encryption key of the panel they came from ({v1}).":
    "Этот ключ не открывает ключи этих пользователей — нужен ключ шифрования панели, с которой они пришли ({v1}).",
  "The key fits, but the panel didn't save the keys just now — try again in a moment.":
    "Ключ подходит, но панель сейчас не сохранила ключи — попробуйте ещё раз чуть позже.",
  "Encryption key of {v1}": "Ключ шифрования панели {v1}",
  "The other panel's encryption key": "Ключ шифрования другой панели",
  "On that panel: Settings → Client configs → Encryption → «Show encryption key» → «Copy». The key is used only in this browser, only now, and is not kept anywhere.":
    "На той панели: Настройки → Конфиги клиентов → Шифрование → «Показать ключ шифрования» → «Копировать». Ключ нужен только этому браузеру и только сейчас — он нигде не сохраняется.",
  "Taking over…": "Принимаем…",
  "Take over the keys": "Принять ключи",
  "Take over the keys…": "Принять ключи…",
  "Take over keys from another panel": "Принять ключи с другой панели",
  "Moved here by a transfer from {v2}: {v1}. Paste that panel's encryption key once — this panel re-seals their keys with its own vault.":
    "Перенесены сюда с {v2}: {v1}. Вставьте ключ шифрования той панели один раз — эта панель перезапечатает их ключи своим хранилищем.",
  "Unassigned devices came here by a transfer from {v1}. Paste that panel's encryption key once — this panel re-seals their configs with its own vault.":
    "Неназначенные устройства перенесены сюда с {v1}. Вставьте ключ шифрования той панели один раз — эта панель перезапечатает их конфиги своим хранилищем.",
  "The users' keys don't change — only what they're sealed with. Their links and configs stay as they are.":
    "Ключи пользователей не меняются — меняется только то, чем они запечатаны. Ссылки и конфиги у пользователей остаются прежними.",
  "Encryption keys still sealed by another panel: {v1}.": "Ключи шифрования всё ещё запечатаны другой панелью: {v1}.",
  "Links changed on another panel: {v1}.": "Ссылки изменены на другой панели: {v1}.",
  "The links of these users were changed or turned off on {v1}. This panel still goes by the old ones, so the links the users have now may not open here.":
    "Ссылки этих пользователей изменили или отключили на стороне {v1}. Эта панель пока знает только прежние, поэтому нынешние ссылки пользователей могут здесь не открываться.",
  "Links changed on {v2}: {v1}. Paste that panel's encryption key once — this panel then goes by the links the users have now.":
    "Ссылки изменены на стороне {v2}: {v1}. Один раз вставьте ключ шифрования той панели — после этого здесь будут действовать нынешние ссылки пользователей.",
  "The links the users have now will open here; the ones they replaced stop opening.":
    "Нынешние ссылки пользователей будут открываться здесь, а прежние перестанут.",
  "This user's link was changed on another panel. Take it over on the Users screen, or rotate the link here.":
    "Ссылку этого пользователя изменили на другой панели. Примите её на экране «Пользователи» или смените ссылку здесь.",
  "Unassigned devices' configs are still sealed by another panel.": "Конфиги неназначенных устройств всё ещё запечатаны другой панелью.",
  "They came here by a transfer from {v1}. Until they are taken over, their stored configs don't open here and new devices' configs aren't stored. Nothing changes for the users themselves.":
    "Они пришли переносом с {v1}. Пока ключи не приняты, их сохранённые конфиги здесь не открываются, а конфиги новых устройств не сохраняются. У самих пользователей всё работает.",
  "This config is sealed with another panel's encryption key — the panel this device came from. Take over its keys on the Users screen, and it opens.":
    "Этот конфиг запечатан ключом шифрования другой панели — той, с которой пришло устройство. Примите её ключи на экране «Пользователи», и он откроется.",
  "This user's key is still sealed by the panel they came from — take over its keys on the Users screen, and the link is built.":
    "Ключ этого пользователя всё ещё запечатан панелью, с которой он пришёл, — примите её ключи на экране «Пользователи», и ссылка соберётся.",
  "Encryption keys of this node's users still sealed by that panel: {v1}.": "Ключи шифрования пользователей этой ноды всё ещё запечатаны той панелью: {v1}.",
  "This node's unassigned devices' configs are still sealed by that panel.": "Конфиги неназначенных устройств этой ноды всё ещё запечатаны той панелью.",
  "Paste its encryption key to take them over.": "Вставьте её ключ шифрования, чтобы принять их.",
  " (WDTT, starting)": " (WDTT, запускается)",
  " (WDTT internal WG, starting)": " (внутр. WG WDTT, запуск)",

  // ── charts (js/charts.js) ──────────────────────────────────────────────────────────────────────
  "Throughput": "Трафик",
  // the Overview's Traffic card: whose rate the number is — the nodes picked in the fleet list, or all of them
  "sum|selected": "по выбранным",
  "sum|aggregate": "всего",
  "no data": "нет данных",
  "Vertical scale — nearest 1/5/10/50/100/500 unit above the peak (≥15% headroom)":
    "Шкала — ближайшее 1/5/10/50/100/500 выше пика (запас ≥15%)",
  "This node isn't reporting right now — showing the last data it sent.":
    "Нода сейчас не отвечает — показаны последние данные.",

  // ── filters and status (js/views.js) ───────────────────────────────────────────────────────────
  // Dropdown options sit in a fixed-width <select>: these must stay at or under the English width.
  "All nodes": "Все ноды",
  "No nodes": "Нет нод",
  "All interfaces": "Все интерфейсы",
  "No interfaces": "Нет интерфейсов",
  "Mesh": "Меш",
  "This node's mesh status:": "Меш-статус ноды:",
  "Click to switch users / devices": "Переключить: пользователи / устройства",
  "Online devices": "Устройства онлайн",

  // ── activity feed item labels (js/views.js EV_ITEMS stays canonical; these are its display forms) ──
  "event|Device": "Устройство",
  "event|User": "Пользователь",
  "event|Node": "Нода",
  "event|Interface": "Интерфейс",
  "event|Turn-proxy": "Turn-прокси",
  "event|Mesh": "Меш",
  "event|Settings": "Настройки",
  "event|Update": "Обновление",
  "All items": "Все объекты",

  // ── the status vocabulary (js/ui.js STATUS_WORDS) ──────────────────────────────────────────────
  // MEASURED, not estimated. The peers grid is `table-layout: fixed` and the status column is 9% — 98px at
  // a 1214px table — so a badge is hard-capped: the English words run 75-89px and the widest ("Unassigned")
  // has 9px of headroom. Every word below was rendered in the real badge and kept at or under 89px, which is
  // why several are not the most literal choice:
  //   Rotating   "Смена ключа" 104 -> "Ротация" 77      Restricted  "Фильтруется" 103 -> "Фильтр" 73
  //   Blocking   "Блокируется" 102 -> "Закрытие" 85     Unassigned  "Не назначен" 99  -> "Свободен" 85
  //   Blocked    "Блокирован"  98  -> "В блоке" 78      Unknown     "Неизвестно"  95  -> "Неясно" 71
  // The hover reason carries the full explanation, so the badge can afford to be terse.
  // Two internal keys read differently on screen: `disabled` shows as Blocked (access revoked), `blocked`
  // as Restricted (the DPI fault).
  "status|Online": "Онлайн",
  "status|Ready": "Готов",
  "status|Pending": "Ожидает",
  "status|Creating": "Создание",
  "status|Rotating": "Ротация",
  "status|Restoring": "Возврат",
  "status|Partial": "Частично",
  "status|Dangling": "Потерян",
  "status|Broken": "Неверный",
  "status|Faulty": "Сбой",
  "status|Blocked": "В блоке",
  "status|Restricted": "Фильтр",
  "status|Expired": "Истёк",
  "status|Expiring": "Истекает",
  "status|Blocking": "Закрытие",
  "status|Unknown": "Неясно",
  "status|Unassigned": "Свободен",
  "status|Orphan": "Чужой",
  "status|Removing": "Удаление",
  "status|Empty": "Пусто",
  "All statuses": "Все статусы",
  "No devices": "Нет устройств",
  "Offline": "Офлайн",

  // ── why a peer is in that state (js/ui.js STATUS_REASONS) ──────────────────────────────────────
  // Hover prose, not chips — these wrap freely, so they are translated in full.
  "reaching the server but the handshake never completes — likely DPI / MTU / wrong {proto} params":
    "доходит до сервера, но хендшейк не завершается — вероятно DPI / MTU / неверные параметры {proto}",
  "WireGuard or AmneziaWG": "WireGuard или AmneziaWG",
  "the interface is up but this device's IP is outside its subnet — the record needs correcting, not the interface":
    "интерфейс поднят, но IP устройства вне его подсети — исправить нужно запись, а не интерфейс",
  "access is blocked — removed from every server until unblocked":
    "доступ закрыт — снят со всех серверов до разблокировки",
  "the access date has passed — removed from every server until the date is extended":
    "срок доступа истёк — снят со всех серверов до продления",
  "the access date is coming up — will be removed from every server when it passes":
    "срок доступа подходит к концу — по истечении будет снят со всех серверов",
  "Interface {iface} is down — {why}": "Интерфейс {iface} не поднят — {why}",

  // ── interface op lifecycle (js/ui.js ifopBusy/ifopDone/ifopFail) ───────────────────────────────
  // Lowercase: these ride inside a tag next to the interface name, mid-phrase. "ignore" is the panel's
  // word for hiding an interface it doesn't manage, so it translates as скрыть, not игнорировать.
  "state|Default": "По умолчанию",
  "A subscription or device with an expiry date shows an orange *about to expire* warning this many days ahead.":
    "Подписка или устройство со сроком действия предупреждает об истечении за столько дней.",
  "theme|dark": "тёмная",
  "theme|light": "светлая",
  "ifop|starting": "запуск",
  "ifop|stopping": "остановка",
  "ifop|restarting": "перезапуск",
  "ifop|applying": "применение",
  "ifop|ignoring": "скрытие",
  "ifop|restoring": "возврат",
  "ifop|started": "запущен",
  "ifop|stopped": "остановлен",
  "ifop|restarted": "перезапущен",
  "ifop|applied": "применено",
  "ifop|ignored": "скрыт",
  "ifop|restored": "возвращён",
  "ifop|failed to start": "не запустился",
  "ifop|failed to stop": "не остановлен",
  "ifop|failed to restart": "не перезапущен",
  "ifop|failed to apply": "не применено",
  "ifop|couldn\u2019t ignore": "не удалось скрыть",
  "ifop|couldn\u2019t restore": "не удалось вернуть",
  "ifop|failed": "ошибка",
  // turn-proxy request verbs (js/turn.js turnPendLabel) — same lowercase mid-phrase register as above
  "ifop|installing": "установка",
  "ifop|rotating": "смена ключей",
  "ifop|deleting": "удаление",
  "ifop|adopting": "адаптация",
  "turn|creating": "создаётся",
  "turn|pending": "в очереди",
  "turn|ready": "готов",
  "Working on the node": "Нода работает",
  "the install failed on the node": "установка не удалась на ноде",
  "download failed": "ошибка загрузки",
  "the change failed on the node": "изменение не применилось на ноде",
  "Save failed on the node": "Не сохранилось на ноде",

  // ── node/panel install lifecycle (js/ui.js procLabel) ──────────────────────────────────────────
  "re-installing": "переустановка",
  "converting to bare-metal": "конвертация в bare-metal",
  "converting to docker": "конвертация в docker",
  "updating": "обновление",
  "uninstalling": "удаление",
  "re-installed": "переустановлен",
  "re-installed and updated": "переустановлен и обновлён",
  "converted to bare-metal": "конвертирован в bare-metal",
  "converted to docker": "конвертирован в docker",
  "updated": "обновлён",
  "changed": "изменился",
  "couldn't check": "не удалось проверить",
  "*GitHub is rate-limiting this panel* for the few sources the published list does not cover, so those rows could not be checked — it is the budget, not the sources. It clears in about {v1} min.":
    "*GitHub ограничивает частоту запросов от этой панели* для тех немногих источников, которых нет в опубликованном списке, — поэтому эти строки проверить не удалось. Дело в лимите, а не в источниках. Он снимется примерно через {v1} мин.",
  "*This panel could not fetch the published client fingerprints*, so it fell back to asking GitHub directly and hit the 60-an-hour limit. Check that the panel can reach *raw.githubusercontent.com* — with it, these rows cost no GitHub budget at all. It clears in about {v1} min.":
    "*Панели не удалось получить опубликованные отпечатки клиентов*, поэтому она обратилась к GitHub напрямую и упёрлась в лимит 60 запросов в час. Проверьте, что панель может достучаться до *raw.githubusercontent.com* — с ним эти строки не тратят лимит GitHub вообще. Лимит снимется примерно через {v1} мин.",
  "not watched": "не отслеживается",
  "Take this interface over: stop that container and run the same server here, keeping its key, port and devices":
    "Перенять этот интерфейс: остановить тот контейнер и поднять тот же сервер здесь, сохранив его ключ, порт и устройства",
  "Take over {v1}":
    "Перенять {v1}",
  "Take it over":
    "Перенять",
  "swgPanel will STOP the container {v1} and run {v2} here instead — same key, same port, same obfuscation, so the configs already on your users' devices keep working, and its devices are imported. That container is only stopped, never deleted: if anything goes wrong the node starts it again, and you can start it yourself to go back. It will not come back on its own afterwards. Give it up to a minute: the container gets a grace period to shut down cleanly, and its runtime takes a moment to clear it away.":
    "swgPanel ОСТАНОВИТ контейнер {v1} и поднимет {v2} здесь — тот же ключ, тот же порт, та же обфускация, поэтому конфигурации, уже стоящие на устройствах ваших пользователей, продолжат работать, а его устройства будут импортированы. Контейнер только останавливается, но не удаляется: если что-то пойдёт не так, нода запустит его снова, и вы сами можете запустить его, чтобы вернуться назад. Сам по себе он больше не поднимется. Дайте до минуты: контейнеру отводится время на корректное завершение, и его среде выполнения нужен момент, чтобы его убрать.",
  "Taking it over — the node does this on its next sync.":
    "Перенимаем — нода сделает это на следующей синхронизации.",
  "Couldn't start the take-over.":
    "Не удалось начать перенос.",
  "took over a container's interface":
    "интерфейс контейнера перенят",
  "container take-over failed":
    "не удалось перенять контейнер",
  "Running inside container {v1} — swgPanel cannot manage it there":
    "Работает внутри контейнера {v1} — swgPanel не может им там управлять",
  "Another program owns this interface: it runs in its own container, from its own config. swgPanel can see it, but a change made here would be undone the next time that container restarts.":
    "Этим интерфейсом владеет другая программа: он работает в своём контейнере и со своей конфигурацией. swgPanel его видит, но изменение, сделанное здесь, откатится при следующем перезапуске того контейнера.",
  "tag|creating": "создаётся",
  "tag|onboarding": "подключается",
  "The node could not set it up — open the error for what to do":
    "Нода не смогла его настроить — откройте ошибку, чтобы понять, что делать",
  "the node refused — open the error above": "нода отказала — откройте ошибку выше",
  "tag|alien": "чужой",
  "its config wasn't published to the subscription — {v1}":
    "его конфиг не попал в подписку — {v1}",
  "The keypair was replaced, but {why}. Its new QR is only in this tab until you reload — show it to the user from here.":
    "Ключи заменены, но {why}. Новый QR есть только в этой вкладке до перезагрузки — покажите его пользователю отсюда.",
  "Another program is running this server — taking it over stops it first":
    "Этот сервер запущен другой программой — при перенятии он будет сначала остановлен",
  "tag|failed": "не удалось",
  "Took {i} over from container {c} — {n} imported. That container is stopped and will not restart; delete it once you are happy, or start it again to go back.":
    "{i} перенят из контейнера {c} — импортировано: {n}. Тот контейнер остановлен и сам не поднимется; удалите его, когда убедитесь, что всё в порядке, или запустите снова, чтобы вернуться назад.",
  "Taking {i} over from container {c} did not finish within {m} min — the node never reported back. Nothing was taken over; check the node is online and try again.":
    "Перенять {i} из контейнера {c} не удалось за {m} мин — нода так и не ответила. Ничего не перенято; проверьте, что нода на связи, и попробуйте ещё раз.",
  "The node could not download this server: {err}. The existing {k} server on {i} keeps running, nothing was changed. Adopt it again later.":
    "Нода не смогла скачать этот сервер: {err}. Прежний сервер {k} на {i} работает дальше, ничего не изменилось. Примите его ещё раз позже.",
  "The node did not take over the WDTT server on {i}: {err}. That server was not changed. Adopt it again when this is fixed.":
    "Нода не приняла сервер WDTT на {i}: {err}. Тот сервер не изменился. Примите его ещё раз, когда причина будет устранена.",
  "blank = random": "пусто = случайно",
  "AmneziaWG obfuscation": "Обфускация AmneziaWG",
  "settings|customised": "изменено",
  "settings|built-in": "встроенная",
  "Given to every new AmneziaWG interface. Leave a cell blank to keep what the node does today — S and H are rolled fresh for each interface, so two interfaces never look alike. WireGuard interfaces ignore all of it.":
    "Выдаётся каждому новому интерфейсу AmneziaWG. Оставьте поле пустым, чтобы всё осталось как сейчас: S и H нода заново разыгрывает для каждого интерфейса, поэтому два интерфейса никогда не выглядят одинаково. Интерфейсы WireGuard всё это игнорируют.",
  "{i} in {c} serves {s}, which overlaps {o} already on this node. In its own container that is fine — each has its own network namespace — but taking it over moves it here, where one subnet cannot be served twice. Take over only one of them, or renumber the other first. Nothing was changed.":
    "{i} в {c} обслуживает {s}, а эта подсеть пересекается с {o}, которая уже есть на этой ноде. В своём контейнере это нормально — у каждого своё сетевое пространство имён, — но перенос переносит интерфейс сюда, где одну подсеть нельзя обслуживать дважды. Перенесите только один из них или сначала смените адресацию у другого. Ничего не изменено.",
  "{i} in {c} is {p}, and this node does not have the {p} tools ({t} and {t}-quick) to stand it up. Install them, then take it over again — {c} was not touched and is still serving.":
    "{i} в {c} — это {p}, а на этой ноде нет инструментов {p} ({t} и {t}-quick), чтобы его поднять. Установите их и повторите перенос — {c} не тронут и продолжает обслуживать клиентов.",
  "AmneziaWG tools are not installed on this node, and this node's installation is managed declaratively — re-running an installer would not survive its next rebuild. Add the AmneziaWG tools to the system configuration that declares this node and rebuild it, then this interface creates itself on the next sync.":
    "На этой ноде не установлены инструменты AmneziaWG, а установка этой ноды описана декларативно — повторный запуск установщика не переживёт следующую пересборку. Добавьте инструменты AmneziaWG в конфигурацию системы, которая описывает эту ноду, и пересоберите её — интерфейс создастся сам на следующей синхронизации.",
  "AmneziaWG tools are not installed on this node. Re-run the swgPanel node installer — it builds them from source on any distribution, and falls back to the userspace datapath where the kernel module cannot load. Then this interface creates itself on the next sync.":
    "На этой ноде не установлены инструменты AmneziaWG. Запустите установщик ноды swgPanel заново — он соберёт их из исходников на любом дистрибутиве, а там, где модуль ядра не поднимается, перейдёт на датапас в пользовательском пространстве. После этого интерфейс создастся сам на следующей синхронизации.",
  "AmneziaWG is only half-installed on this node: awg is present but awg-quick is missing. Re-run the swgPanel node installer — it builds both from source — then this interface creates itself on the next sync.":
    "AmneziaWG на этой ноде установлен наполовину: awg есть, а awg-quick нет. Запустите установщик ноды swgPanel заново — он соберёт оба из исходников, — и интерфейс создастся сам на следующей синхронизации.",
  "WireGuard tools are not installed on this node. Install them with your package manager (on Debian/Ubuntu: apt-get install -y wireguard), then this interface creates itself on the next sync.":
    "На этой ноде не установлены инструменты WireGuard. Установите их пакетным менеджером (в Debian/Ubuntu: apt-get install -y wireguard), и интерфейс создастся сам на следующей синхронизации.",
  "WireGuard tools are not installed on this node, and this node's installation is managed declaratively — installing them by hand would not survive its next rebuild. Add the WireGuard tools to the system configuration that declares this node and rebuild it, then this interface creates itself on the next sync.":
    "На этой ноде не установлены инструменты WireGuard, а установка этой ноды описана декларативно — установка их вручную не переживёт следующую пересборку. Добавьте инструменты WireGuard в конфигурацию системы, которая описывает эту ноду, и пересоберите её — интерфейс создастся сам на следующей синхронизации.",
  "AmneziaWG is only half-installed on this node: awg is present but awg-quick is missing. This node's installation is managed declaratively, so it has to be completed in the system configuration that declares this node rather than by an installer run here — add the full AmneziaWG tools and rebuild, then this interface creates itself on the next sync.":
    "AmneziaWG на этой ноде установлен наполовину: awg есть, а awg-quick нет. Установка этой ноды описана декларативно, поэтому доводить её надо в конфигурации системы, которая описывает эту ноду, а не установщиком, запущенным здесь, — добавьте полный набор инструментов AmneziaWG и пересоберите, после чего интерфейс создастся сам на следующей синхронизации.",
  "this node could not execute the tools that bring an interface up: the kernel refused to start them, so the bring-up never began. This is not a port or subnet conflict. This node's installation is managed declaratively, so this belongs in the system configuration that declares it rather than in a command here: the node daemon must not set NoNewPrivileges, and the security policy and capability set that configuration gives this node have to let the WireGuard tools execute. Restart the node daemon once the change is in — a rebuild does not restart it on its own, so the old unit keeps running.":
    "эта нода не смогла запустить инструменты, которыми поднимается интерфейс: ядро отказалось их стартовать, поэтому подъём даже не начался. Это не конфликт порта или подсети. Установка этой ноды описана декларативно, поэтому это относится к конфигурации системы, которая её описывает, а не к команде здесь: демон ноды не должен выставлять NoNewPrivileges, а политика безопасности и набор capabilities, которые эта конфигурация даёт ноде, должны позволять запускать инструменты WireGuard. Перезапустите демон ноды, когда изменение внесено, — пересборка сама его не перезапускает, и продолжает работать старый юнит.",
  "this node could not execute the tools that bring an interface up: AppArmor refused to start them, so the bring-up never began. This is not a port or subnet conflict. This distribution enforces an AppArmor profile for the WireGuard tools, and a confined program may not switch into its child profile while the calling service runs with NoNewPrivileges — which the node daemon does on an installation older than 1.8.7-beta; updating the node removes it. In dmesg the denial reads: apparmor=\"DENIED\" operation=\"exec\" info=\"no new privs\". To clear it by hand, put those profiles into complain mode on the node:  aa-complain /usr/bin/wg /usr/bin/wg-quick  (apt-get install -y apparmor-utils if that command is missing) — then this interface creates itself on the next sync.":
    "эта нода не смогла запустить инструменты, которыми поднимается интерфейс: AppArmor отказался их стартовать, поэтому подъём даже не начался. Это не конфликт порта или подсети. В этом дистрибутиве для инструментов WireGuard включён профиль AppArmor в режиме enforce, а программа под профилем не может переключиться в дочерний профиль, пока вызывающая служба работает с NoNewPrivileges — так работает демон ноды на установках старше 1.8.7-beta; обновление ноды это убирает. В dmesg отказ выглядит так: apparmor=\"DENIED\" operation=\"exec\" info=\"no new privs\". Чтобы снять вручную, переведите эти профили в режим complain на ноде:  aa-complain /usr/bin/wg /usr/bin/wg-quick  (если команды нет — apt-get install -y apparmor-utils), после чего интерфейс создастся сам на следующей синхронизации.",
  "this node could not execute the tools that bring an interface up: AppArmor refused to start them, so the bring-up never began. This is not a port or subnet conflict. A confined program may not switch into its child profile while the calling service runs with NoNewPrivileges, and this node's installation is managed declaratively — so the fix belongs in the system configuration that declares this node, not in a command here: the node daemon must not set NoNewPrivileges, and the AppArmor policy for the WireGuard tools has to allow /run/wireguard so userspace interfaces stay readable. Restart the node daemon once it is in — a rebuild does not restart it on its own, so the old unit keeps running. Then this interface creates itself on the next sync.":
    "эта нода не смогла запустить инструменты, которыми поднимается интерфейс: AppArmor отказался их стартовать, поэтому подъём даже не начался. Это не конфликт порта или подсети. Программа под профилем не может переключиться в дочерний профиль, пока вызывающая служба работает с NoNewPrivileges, а установка этой ноды описана декларативно — поэтому исправление принадлежит конфигурации системы, которая описывает эту ноду, а не команде здесь: демон ноды не должен выставлять NoNewPrivileges, а политика AppArmor для инструментов WireGuard должна разрешать /run/wireguard, чтобы userspace-интерфейсы оставались читаемыми. Перезапустите демон ноды, когда это будет внесено, — пересборка сама его не перезапускает, и продолжает работать старый юнит. После этого интерфейс создастся сам на следующей синхронизации.",
  "this node could not execute the tools that bring an interface up: the kernel refused to start them, so the bring-up never began. This is not a port or subnet conflict, and the datapath module is not the problem. Either those binaries carry file capabilities that this node's capability bounding set no longer covers, or an exec-control layer (SELinux, fapolicyd, or an AppArmor policy this node cannot read) is denying them. Run on the node:  getcap $(command -v ip) $(command -v wg) $(command -v awg)  for the first, and  dmesg | grep -i 'denied'  for the second — one of them names it. Once the tools run again, this interface creates itself on the next sync.":
    "эта нода не смогла запустить инструменты, которыми поднимается интерфейс: ядро отказалось их стартовать, поэтому подъём даже не начался. Это не конфликт порта или подсети, и модуль датапаса тут ни при чём. Либо на этих бинарниках стоят файловые capabilities, которых больше нет в capability bounding set этой ноды, либо их запуск запрещает слой контроля запуска (SELinux, fapolicyd или политика AppArmor, которую нода не может прочитать). Выполните на ноде:  getcap $(command -v ip) $(command -v wg) $(command -v awg)  для первого и  dmesg | grep -i 'denied'  для второго — что-то из них назовёт причину. Как только инструменты снова запускаются, интерфейс создастся сам на следующей синхронизации.",
  // The RTNETLINK refusal, split three ways in 1.8.7: it used to be ONE sentence naming the container
  // fix and the host fix and no configuration at all, so a declaratively managed node was told to edit
  // a docker-compose.yml it does not have. Same three arms, same order, as the exec-refused set above.
  "the interface tools ran on this node, but the kernel refused the operation they asked for (\"RTNETLINK answers: Operation not permitted\"). This is not a port or subnet conflict: the tools are being denied the network privilege they need. This node's installation is managed declaratively, so this belongs in the system configuration that declares it rather than in a command here: the capability set and the security policy that configuration gives this node have to let the WireGuard tools change network state. Restart the node daemon once the change is in — a rebuild does not restart it on its own, so the old unit keeps running.":
    "инструменты интерфейса на этой ноде запустились, но ядро отказало в операции, которую они запросили («RTNETLINK answers: Operation not permitted»). Это не конфликт порта или подсети: инструментам отказывают в сетевой привилегии, которая им нужна. Установка этой ноды описана декларативно, поэтому это относится к конфигурации системы, которая её описывает, а не к команде здесь: набор capabilities и политика безопасности, которые эта конфигурация даёт ноде, должны позволять инструментам WireGuard менять состояние сети. Перезапустите демон ноды, когда изменение внесено, — пересборка сама его не перезапускает, и продолжает работать старый юнит.",
  "this node's container ran the interface tools, but the kernel refused the operation they asked for (\"RTNETLINK answers: Operation not permitted\"). This is not a port or subnet conflict: the tools are being denied the network privilege they need. A container gets this when its capability set no longer covers what those binaries ask for — give the node NET_ADMIN (in docker-compose.yml: cap_add: [NET_ADMIN]) and recreate it (docker compose up -d), then this interface creates itself on the next sync.":
    "контейнер этой ноды запустил инструменты интерфейса, но ядро отказало в операции, которую они запросили («RTNETLINK answers: Operation not permitted»). Это не конфликт порта или подсети: инструментам отказывают в сетевой привилегии, которая им нужна. У контейнера так бывает, когда его набор capabilities больше не покрывает то, что запрашивают эти бинарники, — выдайте ноде NET_ADMIN (в docker-compose.yml: cap_add: [NET_ADMIN]) и пересоздайте её (docker compose up -d), после чего интерфейс создастся сам на следующей синхронизации.",
  "the interface tools ran on this node, but the kernel refused the operation they asked for (\"RTNETLINK answers: Operation not permitted\"). This is not a port or subnet conflict: the tools are being denied the network privilege they need. On a host that means a security policy is confining them —  dmesg | grep -i 'denied'  names which one. Then this interface creates itself on the next sync.":
    "инструменты интерфейса на этой ноде запустились, но ядро отказало в операции, которую они запросили («RTNETLINK answers: Operation not permitted»). Это не конфликт порта или подсети: инструментам отказывают в сетевой привилегии, которая им нужна. На хосте это значит, что их ограничивает политика безопасности —  dmesg | grep -i 'denied'  покажет какая. После этого интерфейс создастся сам на следующей синхронизации.",
  "this node's container could not execute the tools that bring an interface up: the kernel refused to start them, so the bring-up never began. This is not a port or subnet conflict. A container gets this when its capability set no longer covers what those binaries ask for — give the node NET_ADMIN (in docker-compose.yml: cap_add: [NET_ADMIN]) and recreate it (docker compose up -d), then this interface creates itself on the next sync.":
    "контейнер этой ноды не смог запустить инструменты, которыми поднимается интерфейс: ядро отказалось их стартовать, поэтому подъём даже не начался. Это не конфликт порта или подсети. У контейнера так бывает, когда его набор capabilities больше не покрывает то, что запрашивают эти бинарники, — выдайте ноде NET_ADMIN (в docker-compose.yml: cap_add: [NET_ADMIN]) и пересоздайте её (docker compose up -d), после чего интерфейс создастся сам на следующей синхронизации.",
  "interface conf has no Address": "в конфигурации интерфейса нет Address",
  "no free addresses in subnet": "в подсети не осталось свободных адресов",
  "public_key is not a valid WireGuard key": "public_key не является корректным ключом WireGuard",
  "this public key is already on the interface": "этот публичный ключ уже есть на интерфейсе",
  "allowed_ips must be CIDR(s), e.g. 10.0.0.5/32": "allowed_ips должен быть CIDR, например 10.0.0.5/32",
  "allowed_ips must be CIDR(s), e.g. 0.0.0.0/0 or 10.8.0.0/24": "allowed_ips должен быть CIDR, например 0.0.0.0/0 или 10.8.0.0/24",
  "endpoint must be host:port, a.b.c.d:port or [v6]:port": "адрес подключения должен быть в виде host:port, a.b.c.d:port или [v6]:port",
  "this public key is not on the interface": "этого публичного ключа на интерфейсе нет",
  "listen_port must be a number": "listen_port должен быть числом",
  "listen_port out of range (1-65535)": "listen_port вне диапазона (1–65535)",
  "nothing to set": "нечего задавать",
  "invalid interface name": "недопустимое имя интерфейса",
  "address must be CIDR like 10.99.0.0/31": "адрес должен быть CIDR, например 10.99.0.0/31",
  "private_key required": "требуется private_key",
  "AmneziaWG tools are missing from this node's container image. Update the node (docker compose pull && docker compose up -d) so it runs a current swg-node image, then this interface creates itself on the next sync.":
    "В образе контейнера этой ноды нет инструментов AmneziaWG. Обновите ноду (docker compose pull && docker compose up -d), чтобы она работала на актуальном образе swg-node, и интерфейс создастся сам на следующей синхронизации.",
  "This node's container image has awg but not awg-quick. Update the node (docker compose pull && docker compose up -d) so it runs a current swg-node image, then this interface creates itself on the next sync.":
    "В образе контейнера этой ноды есть awg, но нет awg-quick. Обновите ноду (docker compose pull && docker compose up -d), чтобы она работала на актуальном образе swg-node, и интерфейс создастся сам на следующей синхронизации.",
  "no container given": "контейнер не указан",
  "no wg/awg config found in container {c}": "в контейнере {c} не найдено конфигурации wg/awg",
  "{c} has no config for {i}": "в {c} нет конфигурации для {i}",
  "{c} has {n} wg/awg config(s) but none of them is running ({names}) — nothing to take over":
    "в {c} есть конфигураций wg/awg: {n}, но ни одна из них не запущена ({names}) — перенимать нечего",
  "could not read {p} in {c}": "не удалось прочитать {p} в {c}",
  "{c}: its config has no interface name, key or address to reuse":
    "{c}: в его конфигурации нет ни имени интерфейса, ни ключа, ни адреса, которые можно было бы переиспользовать",
  "{i} in {c} is not actually running — nothing to take over":
    "{i} в {c} на самом деле не запущен — перенимать нечего",
  "{i} in {c} does not match the config we read (its live key is a different one), so taking it over would not keep existing clients working — refusing":
    "{i} в {c} не совпадает с прочитанной конфигурацией (у работающего интерфейса другой ключ), поэтому перенос не сохранил бы работу существующих клиентов — отказано",
  "this node already runs an interface called {i}, so the same name cannot be created here — free it first (delete that interface if it is unused, or move its devices elsewhere). Nothing was changed.":
    "на этой ноде уже работает интерфейс с именем {i}, поэтому создать такое же имя здесь нельзя — сначала освободите его (удалите тот интерфейс, если он не нужен, либо перенесите его устройства). Ничего не изменено.",
  "could not clear the restart policy on {c} — nothing was changed":
    "не удалось снять политику перезапуска с {c} — ничего не изменено",
  "could not stop {c} — nothing was changed": "не удалось остановить {c} — ничего не изменено",
  "{why} — {c} was restarted and is serving again, nothing was taken over":
    "{why} — {c} запущен снова и продолжает обслуживать клиентов, ничего не перенято",
  "name taken": "имя занято",
  "Why this can't be taken over": "Почему его нельзя перенять",
  "This node already runs an interface called {v1}, so the take-over cannot recreate this one under that name — it would collide. Free the name first: open {v1} and delete it if you don't need it, or move its devices to another interface. Nothing has been changed here.":
    "На этой ноде уже работает интерфейс с именем {v1}, поэтому перенос не сможет поднять этот под тем же именем — они столкнутся. Сначала освободите имя: откройте {v1} и удалите его, если он не нужен, либо перенесите его устройства на другой интерфейс. Здесь ничего не изменено.",
  "Container": "Контейнер",
  "Take over": "Перенять",
  "The node does this on its next sync": "Нода сделает это на следующей синхронизации",
  "What happened": "Что произошло",
  "a take-over is already pending on this node": "на этой ноде уже есть незавершённый перенос",
  "bad container name": "неверное имя контейнера",
  "at least one csqtt target is required": "нужна хотя бы одна цель csqtt",
  "invalid iface (letters, digits, - and _; max 15)": "неверное имя интерфейса (буквы, цифры, - и _; не длиннее 15)",
  "no free RAW subnet left in 10.70.0.0/16": "в 10.70.0.0/16 не осталось свободных RAW-подсетей",
  "sub_hide must be a list": "sub_hide должен быть списком",
  "tun_addr must be an IPv4 /24 CIDR, e.g. 10.66.67.1/24":
    "tun_addr должен быть IPv4-подсетью /24, например 10.66.67.1/24",
  "unknown csqtt fork": "неизвестная сборка csqtt",
  "unknown csqtt device": "неизвестное устройство csqtt",
  "Adopting csqtt server": "Принимаем сервер csqtt",
  "Created csqtt peer": "Создано устройство csqtt",
  "Imported csqtt user from adopted server": "Устройство csqtt импортировано с принятого сервера",
  "act|Imported csqtt device from adopted server": "Устройство csqtt импортировано с принятого сервера",
  "Imported peer from an adopted container": "Устройство импортировано из перенятого контейнера",
  "Removed csqtt instance": "Удалён экземпляр csqtt",
  "Rotated csqtt peer password": "Пароль устройства csqtt заменён",
  "Set csqtt instance": "Настроен экземпляр csqtt",
  "Moved RAW-IP": "RAW-IP перенесён",
  "tag|ignored": "скрыт",
  // a turn client's catalogue badges (js/turn.js ClientEntryBadges)
  "tag|plain": "без маскировки",
  "tag|Native": "нативный",
  "tag|crossplatform": "кроссплатформенный",
  "tag|app": "приложение",
  // the flow map's bubble: what the number is — a range's total, or a live rate
  "fm|volume": "объём",
  "fm|throughput": "скорость",
  "Another program owns this interface — it runs in its own container":
    "Этим интерфейсом владеет другая программа — он работает в своём контейнере",
  "col|Device": "Устройство",
  "unnamed": "без имени",
  "This interface runs inside the container *{v1}*, from that container's own config — swgPanel can see it but cannot manage it there, and a change made here would be undone the next time that container restarts. *Take over* stops that container and runs the same server natively, keeping its key, port and devices.":
    "Этот интерфейс работает внутри контейнера *{v1}*, со своей конфигурацией — swgPanel его видит, но управлять им там не может, и изменение, сделанное здесь, откатится при следующем перезапуске того контейнера. *Перенять* остановит тот контейнер и поднимет тот же сервер нативно, сохранив его ключ, порт и устройства.",
  "the node no longer reports this interface inside that container — it may have been stopped, or the container removed.":
    "нода больше не сообщает об этом интерфейсе внутри того контейнера — возможно, он остановлен или контейнер удалён.",
  "tag|taking over": "перенимаем",
  "Withdraw": "Отозвать",
  "Withdraw the request — nothing has happened on the node yet":
    "Отозвать запрос — на ноде ещё ничего не произошло",
  "Request withdrawn.": "Запрос отозван.",
  "Could not withdraw it.": "Не удалось отозвать.",
  "Stop ignoring it — show it on the node again":
    "Перестать игнорировать — снова показывать на ноде",
  "Back on the node screen.": "Снова на экране ноды.",
  "Could not restore it.": "Не удалось вернуть.",
  "in {v1}": "в {v1}",
  "No upstream source is tracked for this client — a format change here would not raise a flag.":
    "Для этого клиента не отслеживается ни один источник — смена формата здесь не поднимет флаг.",
  "The tracked file could not be fetched — the check did not run.":
    "Отслеживаемый файл не удалось получить — проверка не выполнялась.",
  "up to date": "актуален",
  "re-install aborted": "переустановка прервана",
  "convert aborted": "конвертация прервана",
  // 1 char over budget: the four aborted states each need their own noun to stay distinguishable, and
  // this tag sits alone on a node card with room beside it.
  // budget-ok: alone on a node card, measured
  "update aborted": "обновление прервано",
  "uninstall aborted": "удаление прервано",
  "re-install failed": "ошибка переустановки",
  "convert failed": "ошибка конвертации",
  "Not a secure connection": "Соединение не защищено",
  "Your browser only provides Web Crypto over https:// (or http://localhost), so creating devices, unlocking the Encryption Vault and showing configs or QR codes will not work here. Monitoring is unaffected.":
    "Браузер выдаёт Web Crypto только по https:// (или http://localhost), поэтому здесь не будут работать создание устройств, разблокировка Хранилища шифрования и показ конфигов и QR-кодов. На мониторинг это не влияет.",
  "This panel needs a secure connection: your browser only provides the Web Crypto it uses to generate keys over https:// (or http://localhost). Reach the panel over https://, or tunnel it to http://127.0.0.1.":
    "Панели нужно защищённое соединение: браузер выдаёт Web Crypto, которым генерируются ключи, только по https:// (или http://localhost). Откройте панель по https:// или пробросьте её на http://127.0.0.1.",
  "update failed": "ошибка обновления",
  "uninstall failed": "ошибка удаления",
  "take-over failed": "не удалось перенять сервер",
  "proc|failed": "ошибка",
  // a node that never enrolled: its "re-install" is really a first install
  "installing": "установка",
  "installed": "установлен",
  "installed and updated": "установлен и обновлён",
  "install aborted": "установка прервана",
  "install failed": "ошибка установки",
  "Dismiss — show the node's actual status": "Скрыть — показать реальный статус ноды",
  "Couldn't dismiss.": "Не удалось скрыть.",
  "Command failed on the node": "Команда не выполнилась на ноде",

  // ── modal and sheet chrome (js/ui.js) ──────────────────────────────────────────────────────────
  "Back": "Назад",
  "Cancel": "Отмена",
  "Close": "Закрыть",
  "Confirm": "Подтвердить",
  "Working…": "Выполняю…",
  "Details": "Подробности",
  "Discard": "Отменить",
  "Keep editing": "Продолжить",
  "Discard unsaved changes?": "Отменить несохранённое?",
  // The typed word lands LAST in Russian and first in English — which is exactly why the sentence is one
  // key with a {name} marker the renderer splits on, rather than two fragments around a <b>.
  "Confirm by typing {name}": "Подтвердите вводом {name}",
  "Error": "Ошибка",
  // 4->10 chars, the largest overage in the catalog. Measured rather than guessed: the button grows 77->115px
  // inside the banner's command row, the command box absorbs it (1073->1035px) without clipping, and the
  // banner keeps its exact height. "Копир." would fit the budget and read like a truncation bug.
  // budget-ok: measured — banner keeps its height, command box absorbs the 38px
  "Copy": "Копировать",
  "Command copied": "Команда в буфере",

  // ── lifecycle and turn-proxy hints (js/ui.js) ──────────────────────────────────────────────────
  "Access expired": "Доступ истёк",
  "About to expire": "Скоро истечёт",
  "Connected via": "Подключён через",
  "Last connected via": "Был подключён через",

  // ── app bar (js/ui.js) ─────────────────────────────────────────────────────────────────────────
  "Theme: Auto (follows your system) — click for Light": "Тема: авто (как в системе) — нажмите для светлой",
  "Theme: Light — click for Dark": "Тема: светлая — нажмите для тёмной",
  "Theme: Dark — click for Auto": "Тема: тёмная — нажмите для авто",

  // ── config-storage banner (js/ui.js StoreOffBanner) ────────────────────────────────────────────
  "This panel is managed declaratively, so its config-storage setting comes from its configuration. Set this and rebuild (existing devices then need a one-time Rotate-keys to capture a config):":
    "Эта панель управляется декларативно, поэтому настройка хранения конфигов задаётся её конфигурацией. Задайте это и пересоберите (существующим устройствам затем нужна разовая смена ключей, чтобы конфиг сохранился):",
  "Config storage is off.": "Хранение конфигов выключено.",
  "Client configs (with their private keys) aren't kept on the panel, so QR codes and downloads only work right after a device is created — existing devices can't be re-shared. Run this on the {host} to enable it (existing devices then need a one-time Rotate-keys to capture a config):":
    "Конфиги клиентов (с приватными ключами) не хранятся на панели — QR и загрузка работают только сразу после создания устройства, переотправить существующие нельзя. Чтобы включить, выполните на {host} (существующим устройствам затем понадобится однократная смена ключей, чтобы конфиг сохранился):",
  "Docker host": "хосте Docker",
  "panel host": "хосте панели",

  // ── peer-grid columns (js/grids.js) ────────────────────────────────────────────────────────────
  // One key drives both the <th> and the narrow-screen data-label, so they cannot disagree. Held tight:
  // a column header sets the column's minimum width. `col|` context because several of these words mean
  // something else elsewhere ("Node" the machine vs the column, "Total" the sum vs the column).
  "col|Status": "Статус",
  "col|User": "Пользователь",
  "col|Title": "Название",
  "col|Endpoint": "Эндпоинт",
  "col|Address": "Адрес",
  "col|Node": "Нода",
  "col|IF": "IF",
  "col|Devices": "Устройства",
  "col|Nodes": "Ноды",
  "col|Online": "Онлайн",
  "col|Rate": "Скорость",
  "col|Total": "Всего",
  "Untitled": "Без имени",

  // ── peer-grid rows, actions and pager (js/grids.js) ────────────────────────────────────────────
  "Double-click for QR / configs": "Двойной клик — QR и конфиги",
  "Click to open this user's details": "Открыть карточку пользователя",
  "Assign this device to a user": "Назначить устройство пользователю",
  "Show QR / configs": "Показать QR и конфиги",
  "Unavailable while the node is down / converting": "Недоступно, пока нода не в строю или конвертируется",
  "Edit device": "Изменить устройство",
  "Delete device": "Удалить устройство",
  "Unassign device": "Отвязать устройство",
  "Recreate & rekey — {iface} is gone with no recoverable key; recreate it fresh and reissue every client's config":
    "Пересоздать с новым ключом — {iface} утерян, ключ восстановить нельзя; создать заново и переиздать конфиги всем клиентам",
  "Restore interface {iface} (recreate the missing interface with its original identity — recovers every device on it)":
    "Восстановить интерфейс {iface} (создать пропавший интерфейс с прежней идентичностью — вернёт все его устройства)",
  "Fix address — {ip} is outside {iface}'s subnet": "Исправить адрес — {ip} вне подсети {iface}",
  "Search title, address…": "Поиск по имени, адресу…",
  "New device": "Новое устройство",
  "Rows per page": "Строк на странице",
  "{from}–{to} of {total}": "{from}–{to} из {total}",
  "Older release": "Предыдущий релиз",
  "Newer release": "Следующий релиз",
  // budget-ok: the changelog nav pair is centred in a 644px header and measures 193px together —
  // measured, nothing clipped
  "‹ Prev": "‹ Предыдущая",
  // budget-ok: see "‹ Prev" — same centred group
  "Next ›": "Следующая ›",

  // ── peer + user actions (js/peer-actions.js) ───────────────────────────────────────────────────
  // Counted nouns go through plural() (see PLURALS below) — Russian picks between three forms by the last
  // digit, so "3 интерфейса" and "5 интерфейсов" cannot both come from one string with an "s" glued on.
  // budget-ok: toast, wraps
  "This user has no devices to rotate.": "У этого пользователя нет устройств для смены ключей.",
  "Rotate all keys · {name}": "Смена всех ключей · {name}",
  "Rotate all keys": "Сменить ключи",
  // The count is INTERPOLATED, so it arrives nominative ("1 пир", "3 пира") and cannot be declined. The first
  // draft read "у всех {what}" — after «у всех» Russian demands the genitive, so it rendered "у всех 1 пир".
  // Fixed by restructuring rather than by fighting the grammar: the count now sits after a colon, where the
  // nominative is correct for every number. Same trick as the port-conflict message. Only visible by looking
  // at the rendered dialog — no check can see it.
  "Rotate the keys for all {what} of {name}. Every existing config, QR and link stops working — each device must re-import. This can't be undone.":
    "Смена ключей у пользователя {name}. Затронуто: {what}. Все существующие конфиги, QR и ссылки перестанут работать — каждое устройство придётся импортировать заново. Отменить нельзя.",
  // budget-ok: toast, wraps
  "Rotated keys for {count} — every device must re-import.": "Ключи сменены: {count} — каждое устройство нужно импортировать заново.",
  "Unassign device · {name}": "Отвязать устройство · {name}",
  "Unassign": "Отвязать",
  "This revokes access immediately and is irreversible — the keys change, so re-assigning later means sending the user a brand-new QR / config to import.":
    "Доступ отзывается сразу и необратимо — ключи меняются, поэтому при повторной привязке пользователю нужно выдать новый QR или конфиг.",
  "Delete": "Удалить",
  "Delete this entry?": "Удалить эту запись?",
  "Delete webhook": "Удалить вебхук",
  "Delete custom list": "Удалить свой список",
  "This is irreversible — the device's key is removed from every interface it has a connection on.":
    "Действие необратимо — ключ устройства удаляется со всех интерфейсов, где у него есть подключение.",

  // ── restoring a missing interface / fixing an out-of-subnet address ─────────────────────────────
  "more than {count}": "больше {count}",
  "This isn't a brief hiccup or a device still being created — the interface has stayed missing for {dur}.":
    "Это не кратковременный сбой и не устройство в процессе создания — интерфейс отсутствует уже {dur}.",
  "the operator vault": "хранилища оператора",
  "the node's own backup": "резервной копии на ноде",
  "The panel has no saved configuration for interface {iface} on {node} yet, so it can't be recreated automatically. {gate}":
    "У панели пока нет сохранённой конфигурации интерфейса {iface} на {node}, поэтому пересоздать его автоматически нельзя. {gate}",
  "Recreate the missing interface {iface} on {node} with its ORIGINAL server key (from {src}) and saved settings. This restores the INTERFACE, not a single device — every device on {iface} re-converges over the next few syncs, and existing clients keep working (no new QR / config to distribute). {unlock}{gate}":
    "Пересоздать пропавший интерфейс {iface} на {node} с ИСХОДНЫМ ключом сервера (из {src}) и сохранёнными настройками. Восстанавливается ИНТЕРФЕЙС, а не одно устройство — все устройства на {iface} сойдутся за несколько синхронизаций, а существующие клиенты продолжат работать (раздавать новые QR и конфиги не нужно). {unlock}{gate}",
  "You'll be asked to unlock the vault first to release the escrowed key. ":
    "Сначала попросим разблокировать хранилище, чтобы выдать депонированный ключ. ",
  "Recreate the missing interface {iface} on {node} with its saved settings. This restores the INTERFACE, not a single device. The original server key can't be recovered, so the interface gets a NEW key — every client on {iface} must re-import a fresh QR / config. {gate}":
    "Пересоздать пропавший интерфейс {iface} на {node} с сохранёнными настройками. Восстанавливается ИНТЕРФЕЙС, а не одно устройство. Исходный ключ сервера восстановить нельзя, поэтому интерфейс получит НОВЫЙ ключ — каждому клиенту на {iface} придётся импортировать свежий QR или конфиг. {gate}",
  // budget-ok: sheet title, 620px wide
  "Restore interface · {where}": "Восстановление интерфейса · {where}",
  "Restore interface": "Восстановить интерфейс",
  // The same repair for an interface the node still REPORTS but whose device is gone. "Пересобрать", not
  // "восстановить": the operator is looking at a card the node is actively reporting, and calling that
  // "missing" reads as the panel being confused rather than as a diagnosis.
  "Rebuild interface · {where}": "Пересборка интерфейса · {where}",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Rebuild interface": "Пересобрать интерфейс",
  "The node still lists the interface, but the system no longer has it — rebuild it from the saved config with its original server key":
    "Нода ещё видит интерфейс, но в системе его уже нет — пересоберите его из сохранённой конфигурации с исходным ключом сервера",
  "Confirming it's really down (a couple of minutes) before Rebuild is offered":
    "Убеждаемся, что он действительно лежит (пара минут), прежде чем предлагать пересборку",
  "This isn't a brief bounce — the interface has been down on the node for {dur}.":
    "Это не короткий перезапуск — интерфейс лежит на ноде уже {dur}.",
  "Rebuild the down interface {iface} on {node} with its ORIGINAL server key (from {src}) and saved settings. The node still lists it, but the system no longer has it — there is nothing left to restart, so this recreates it. Every device on {iface} re-converges over the next few syncs and existing clients keep working (no new QR / config to distribute). {unlock}{gate}":
    "Пересобрать лежащий интерфейс {iface} на {node} с ИСХОДНЫМ ключом сервера (из {src}) и сохранёнными настройками. Нода ещё видит его, но в системе его уже нет — перезапускать нечего, он будет создан заново. Все устройства на {iface} сойдутся за несколько синхронизаций, а уже розданные клиентам конфиги продолжат работать (перевыпускать QR не нужно). {unlock}{gate}",
  "Rebuild the down interface {iface} on {node} with its saved settings. The node still lists it, but the system no longer has it — there is nothing left to restart. Its original server key can't be recovered, so the interface comes back with a NEW key — every client on {iface} must re-import a fresh QR / config. {gate}":
    "Пересобрать лежащий интерфейс {iface} на {node} с сохранёнными настройками. Нода ещё видит его, но в системе его уже нет — перезапускать нечего. Исходный ключ сервера восстановить неоткуда, поэтому интерфейс вернётся с НОВЫМ ключом — каждому клиенту на {iface} придётся заново импортировать конфиг или QR. {gate}",
  // budget-ok: toast, wraps
  "Vault restore failed: {err}": "Не удалось восстановить из хранилища: {err}",
  "Restoring interface {iface} on {node} — its devices re-converge over the next syncs.":
    "Восстанавливаем интерфейс {iface} на {node} — его устройства сойдутся за следующие синхронизации.",
  "Interface {iface} is back — rekeying {count}; hand out the fresh configs.":
    "Интерфейс {iface} вернулся — меняем ключи: {count}; раздайте свежие конфиги.",
  "No interfaces to restore yet — a missing interface must persist a couple of minutes first.":
    "Восстанавливать пока нечего — интерфейс должен отсутствовать хотя бы пару минут.",
  // budget-ok: modal body, wraps
  " Existing clients keep working — no re-distribution.": " Существующие клиенты продолжат работать — раздавать заново не нужно.",
  " One has no recoverable key, so it gets a new one and those clients must re-import.":
    " У одного ключ восстановить нельзя — он получит новый, и его клиентам нужен повторный импорт.",
  " {n} have no recoverable key, so they get a new one and those clients must re-import.":
    " У {n} ключ восстановить нельзя — они получат новые, и их клиентам нужен повторный импорт.",
  "Restore {count} · {node}": "Восстановить {count} · {node}",
  // budget-ok: confirm button, foot has a grow spacer
  "Restore {n}": "Восстановить {n}",
  "Recreate {count} missing on {node} with their saved settings and, where recoverable, their ORIGINAL server keys — every device re-converges.{vault}{newkey} This is the node-rebuild recovery: after re-installing the box, one press brings its interfaces back.":
    "Пересоздать пропавшие ({count}) на {node} с сохранёнными настройками и, где возможно, с ИСХОДНЫМИ ключами сервера — все устройства сойдутся.{vault}{newkey} Это восстановление после пересборки ноды: переустановили сервер — одно нажатие возвращает его интерфейсы.",
  " You'll unlock the vault once to release the escrowed keys.":   // budget-ok: modal body, wraps
    " Хранилище нужно будет разблокировать один раз, чтобы выдать депонированные ключи.",
  "new key": "новый ключ",
  "(from vault)": "(из хранилища)",
  "{iface}: {err}": "{iface}: {err}",
  "Restoring {count} on {node}{failed} — devices re-converge over the next syncs.":
    "Восстанавливаем {count} на {node}{failed} — устройства сойдутся за следующие синхронизации.",
  " ({n} failed)": " ({n} с ошибкой)",
  "kind|device": "устройство",
  "kind|user": "пользователь",
  "This isn't a transient state — the address has stayed out of range for {dur}.":
    "Это не временное состояние — адрес вне диапазона уже {dur}.",
  // budget-ok: sheet title, 620px wide
  "Fix {who} · {where}": "Исправить {who} · {where}",
  "Fix address": "Исправить адрес",
  "This device's address {ip} is outside {iface}'s subnet on {node}, so the node can't add it. Fix reassigns the device the LOWEST free address in {iface}'s subnet — the next one not already taken by another device on that interface — then the node re-converges. If this device runs on {iface} across several nodes, they all move to the one new address. Keys and PSK stay the same. {gate}":
    "Адрес устройства {ip} вне подсети {iface} на {node}, поэтому нода не может его добавить. Исправление выдаст устройству САМЫЙ МЛАДШИЙ свободный адрес в подсети {iface} — первый не занятый другим устройством на этом интерфейсе — после чего нода сойдётся. Если это устройство подключено к {iface} сразу на нескольких нодах, все подключения перейдут на один новый адрес. Ключи и PSK не меняются. {gate}",
  "Address fixed{to}.": "Адрес исправлен{to}.",
  "Nothing to restore yet — a missing interface must persist a couple of minutes before it's offered.":
    "Восстанавливать пока нечего — интерфейс должен отсутствовать пару минут, прежде чем это предложат.",
  // budget-ok: sheet title, 620px wide
  "Restore {count} missing": "Восстановить пропавшие ({count})",
  "Recreate {count} missing with saved settings and, where recoverable, the ORIGINAL server key — every dangling device on {them} re-converges.{dirty} Only interfaces missing long enough to be a real outage are included.":
    "Пересоздать пропавшие ({count}) с сохранёнными настройками и, где возможно, с ИСХОДНЫМ ключом сервера — все потерянные устройства на {them} сойдутся.{dirty} Включены только интерфейсы, отсутствующие достаточно долго, чтобы это был настоящий сбой.",
  "ref|it": "нём",
  "ref|them": "них",
  "Restoring {count} — devices re-converge over the next syncs.":
    "Восстанавливаем {count} — устройства сойдутся за следующие синхронизации.",
  "Nothing to fix yet — a broken address must persist a couple of minutes before it's offered.":
    "Исправлять пока нечего — неверный адрес должен продержаться пару минут, прежде чем это предложат.",
  // budget-ok: sheet title, 620px wide
  "Fix {count}": "Исправить {count}",
  // budget-ok: confirm button, foot has a grow spacer
  "Fix {n}": "Исправить {n}",
  "Reassign each of these {count} the LOWEST free address in its interface's subnet (the next one not already taken on that interface), then let the nodes re-converge. Keys and PSK are unchanged. Only records wrong long enough to be a real mismatch are included.":
    "Выдать каждому из этих устройств ({count}) САМЫЙ МЛАДШИЙ свободный адрес в подсети его интерфейса (первый не занятый на этом интерфейсе), после чего ноды сойдутся. Ключи и PSK не меняются. Включены только записи, неверные достаточно долго, чтобы это было настоящим расхождением.",
  // budget-ok: toast, wraps
  "Fixed {count}.": "Исправлено: {count}.",

  // ── block / unblock (js/peer-actions.js) ───────────────────────────────────────────────────────
  "Block access": "Закрыть доступ",
  "Block access · {name}": "Закрыть доступ · {name}",
  "Unblock access": "Открыть доступ",
  "Unblock access · {name}": "Открыть доступ · {name}",
  "Block": "Заблокировать",
  "Unblock": "Разблокировать",
  "This removes the device from every server it has a connection on, cutting it off within a sync. The keys are unchanged, so unblocking later restores the same config — no new QR needed.":
    "Устройство снимается со всех серверов, где у него есть подключение, и отключается в течение синхронизации. Ключи не меняются, поэтому при открытии доступа заработает тот же конфиг — новый QR не нужен.",
  "This restores the device on every server it has a connection on. It reconnects with its existing keys once the servers converge.":
    "Устройство возвращается на все серверы, где у него есть подключение, и переподключается со своими ключами, как только серверы сойдутся.",
  "This blocks every device of this user and, if they have a subscription, disables its page — the link still resolves but shows “Subscription disabled”. Nothing is deleted: unblocking restores connectivity and the same subscription URL.":
    "Блокируются все устройства пользователя, а если у него есть подписка — отключается её страница: ссылка по-прежнему открывается, но показывает «Подписка отключена». Ничего не удаляется: при открытии доступа возвращаются и связь, и тот же адрес подписки.",
  "This restores every device and re-enables the subscription page. Connections come back once the servers converge.":
    "Возвращаются все устройства и включается страница подписки. Соединения восстановятся, как только серверы сойдутся.",
  "Blocked because the user is blocked — unblock the user": "Закрыт вместе с пользователем — откройте доступ пользователю",

  // ── the user picker (js/peer-actions.js UserCombo) ─────────────────────────────────────────────
  "— unassigned —": "— не назначен —",
  // budget-ok: input placeholder, hint only
  "Assign to a user…": "Назначить пользователю…",
  // budget-ok: combo popover, sizes to content
  "no match": "нет совпадений",
  "{v1} more — type to narrow": "ещё {v1} — уточните поиском",
  // budget-ok: combo popover, sizes to content
  "no users yet": "пользователей пока нет",

  // ── panel settings (js/screen-settings.js) ─────────────────────────────────────────────────────
  // Account, external API, TLS & access, the encryption vault, routing and blocking, subscriptions.
  // budget-ok: breadcrumb, own line
  "Account": "Учётная запись",
  // budget-ok: <h3>, own line
  "Admin login": "Вход администратора",
  "Change the panel username and password. Takes effect immediately — you'll be asked to sign in again. Changing the password also reconnects your *Encryption Vault* to it — the encryption key itself is unchanged, so stored configs and subscription links keep working (no re-issue).":
    "Смена логина и пароля панели. Действует сразу — вас попросят войти заново. Смена пароля также заново привязывает к нему ваше *хранилище шифрования* — сам ключ шифрования не меняется, поэтому сохранённые конфиги и ссылки на подписки продолжают работать (перевыпуск не нужен).",
  "Current password": "Текущий пароль",
  "required to confirm changes": "нужен для подтверждения изменений",
  "New password": "Новый пароль",
  "leave blank to keep current": "оставьте пустым, чтобы не менять",
  "Confirm new password": "Повторите новый пароль",
  // budget-ok: toast, wraps
  "Enter a valid http(s) URL.": "Введите корректный http(s)-адрес.",
  "Webhook saved. This is its *signing secret* — shown once. Every delivery carries an `X-SWG-Signature: sha256=HMAC(secret, body)` header so you can verify it's from this panel.":
    "Вебхук сохранён. Это его *секрет подписи* — показывается один раз. В каждой доставке идёт заголовок `X-SWG-Signature: sha256=HMAC(secret, body)`, по которому можно убедиться, что запрос от этой панели.",
  "Secret": "Секрет",
  // budget-ok: field <label>, own line
  "Payload URL": "URL для полезной нагрузки",
  "The panel POSTs a JSON body here on each selected event. A signing secret is generated on save.":
    "Панель шлёт сюда POST с JSON на каждое выбранное событие. Секрет подписи генерируется при сохранении.",
  "Events": "События",
  "Deliveries enabled": "Доставка включена",
  "Revoke API token": "Отозвать API-токен",
  "Revoke": "Отозвать",
  "Revoke *{label}*? Any integration still using it stops working immediately.":
    "Отозвать *{label}*? Любая интеграция, которая им пользуется, сразу перестанет работать.",
  "External API": "Внешний API",
  "A *read-only* REST + Prometheus surface for external monitoring and automation — Grafana, Uptime Kuma, Prometheus, Terraform/Ansible. No token can ever change the fleet. Authenticate with a bearer token below; `/healthz` and `/api/v1/health` stay open as liveness probes.":
    "Интерфейс *только для чтения*: REST и Prometheus для внешнего мониторинга и автоматизации — Grafana, Uptime Kuma, Prometheus, Terraform/Ansible. Никакой токен не может изменить флот. Авторизация — bearer-токеном ниже; `/healthz` и `/api/v1/health` остаются открытыми как пробы живости.",
  "The API is *off* — endpoints return 401. Minting a token turns it on, or flip the switch above.":
    "API *выключен* — эндпоинты отвечают 401. Выпуск токена включит его, либо переключите тумблер выше.",
  "Access tokens": "Токены доступа",
  "Label (e.g. grafana, prometheus)": "Метка (например grafana, prometheus)",
  "Create token": "Создать токен",
  "New token *{label}* — copy it now, it won't be shown again.": "Новый токен *{label}* — скопируйте сейчас, больше он не покажется.",
  "Token": "Токен",
  "No tokens yet — create one to let an external system read the fleet.": "Токенов пока нет — создайте, чтобы внешняя система могла читать состояние флота.",
  // the CSQTT app's access (1.8.12 item 27): Settings → Integrations → Apps, and the «Code for the app» sheet. No string
  // here says «подключ…» (a device's VPN connections keep that word) and none calls the app's access a token.
  "Setting up from the CSQTT app?": "Ставите через приложение CSQTT?",
  "Code for the app": "Код для приложения",
  "Scan it in the CSQTT app, or copy it there.": "Отсканируйте его в приложении CSQTT или скопируйте туда.",
  "Valid until {v1}, once.": "Действует до {v1}, один раз.",
  "The app will be able to add nodes, and create, restart and delete CSQTT servers.": "Приложение сможет добавлять ноды, а также создавать, перезапускать и удалять серверы CSQTT.",
  "Apps that can add nodes, and create, restart and delete CSQTT servers. The External API switch does not affect them.":
    "Приложения, которые могут добавлять ноды, а также создавать, перезапускать и удалять серверы CSQTT. Выключатель внешнего API на них не влияет.",
  "No app has access yet.": "Пока ни у одного приложения нет доступа.",
  "Revoke access": "Отозвать доступ",
  "Revoke *{label}*? The app loses access to this panel at once. What it created stays.":
    "Отозвать *{label}*? Приложение сразу потеряет доступ к панели. Всё, что оно создало, останется.",
  "App added: {v1}": "Приложение добавлено: {v1}",
  "added {v1}": "добавлено {v1}",
  "via the app {v1}": "через приложение {v1}",
  // the control API: Settings → Integrations → Control API
  "via the API: {v1}": "через API: {v1}",
  "Users, devices, groups, subscriptions, limits, messages": "Пользователи, устройства, группы, подписки, лимиты, сообщения",
  "Nodes and interfaces": "Ноды и интерфейсы",
  "Nodes, VPN servers, turn proxies, updates": "Ноды, VPN-серверы, turn-прокси, обновления",
  "Routing and blocking": "Маршрутизация и блокировки",
  "Exits, rules, filters, lists, open ports, call links": "Выходы, правила, фильтры, списки, открытые порты, ссылки на звонки",
  "Events, statistics, settings, webhooks, backup": "События, статистика, настройки, вебхуки, резервная копия",
  "No access": "Нет доступа",
  "Read": "Смотреть",
  "Change": "Менять",
  "Users and devices": "Пользователи и устройства",
  "Changes everything": "Меняет всё",
  "{v1}: change": "{v1}: менять",
  "{v1}: read": "{v1}: смотреть",
  "only what it created": "только созданное им самим",
  "Only on {v1}": "Только на {v1}",
  "None of its nodes is left": "Ни одной из его нод больше нет",
  "Reads configs": "Читает конфиги",
  "Only its own users": "Только свои пользователи",
  "Creates users and devices, manages only those and hands out their configs.": "Создаёт пользователей и устройства, управляет только ими и выдаёт их конфиги.",
  "The whole panel": "Вся панель",
  "Manages everything, except the panel’s password, its address and these accesses.": "Управляет всем, кроме пароля панели, её адреса и этих доступов.",
  "Access “{v1}”": "Доступ «{v1}»",
  "New access": "Новый доступ",
  "Create access": "Создать доступ",
  "access|Name": "Название",
  "For example, Telegram bot": "Например, Telegram-бот",
  "Start from": "С чего начать",
  "What it may do": "Что ему можно",
  "Only what it created": "Только созданное им самим",
  "It neither sees nor changes your other users, devices and groups.": "Остальных ваших пользователей, устройств и групп он не видит и не меняет.",
  "Only chosen nodes": "Только выбранные ноды",
  "It sees only these nodes and adds devices only on them.": "Видит только эти ноды и добавляет устройства только на них.",
  "Can read configs and make subscription links": "Может читать конфиги и делать ссылки-подписки",
  "Whoever has this token can read every config this access can see.": "Тот, у кого есть этот токен, прочитает любой конфиг, который виден этому доступу.",
  "Without this, a WireGuard or AmneziaWG config is given once, when the device is created.": "Без этого конфиг WireGuard или AmneziaWG выдаётся один раз, при создании устройства.",
  "Token for “{v1}”": "Токен для «{v1}»",
  "Copy the token now. It is not shown again.": "Скопируйте токен сейчас. Больше он не покажется.",
  "New token for “{v1}”?": "Новый токен для «{v1}»?",
  "Make a new token": "Создать новый токен",
  "The current token stops working at once: put the new one into the program that uses it. What this access may do stays the same.": "Нынешний токен сразу перестанет работать: впишите новый в программу, которая им пользуется. Что доступу можно, не изменится.",
  "Revoke “{v1}”?": "Отозвать «{v1}»?",
  "Its token stops working at once. Users, devices and everything else it created stay.": "Его токен сразу перестанет работать. Пользователи, устройства и всё остальное, что он создал, останутся.",
  "Control API": "API управления",
  "Lets another program manage the panel: a bot, a site, a script. Each one gets its own access and its own token.": "Через него панелью управляет другая программа: бот, сайт, скрипт. У каждой свой доступ и свой токен.",
  "How to use it": "Как пользоваться",
  "The panel could not write its settings, so nothing was changed. Check the free space on its server.": "Панель не смогла записать настройки, поэтому ничего не изменилось. Проверьте свободное место на её сервере.",
  "The panel did not answer. Look at the list: the change may have been made.": "Панель не ответила. Посмотрите на список: изменение могло сохраниться.",
  "Updated group": "Группа изменена",
  "The control API is off: accesses are kept, but their tokens do not work.": "API управления выключен: доступы сохранены, но их токены не работают.",
  "Created {v1}, used {v2}": "Создан {v1}, использован {v2}",
  "Created {v1}, not used yet": "Создан {v1}, ещё не использован",
  "No accesses yet.": "Доступов пока нет.",
  "Add access": "Добавить доступ",
  "Created access to the control API": "Создан доступ к API управления",
  "Changed access to the control API": "Изменён доступ к API управления",
  "New token for the control API": "Новый токен API управления",
  "Revoked access to the control API": "Отозван доступ к API управления",
  "Turned on the control API": "API управления включён",
  "Turned off the control API": "API управления выключен",
  "Renewed user": "Пользователь продлён",
  "This access is gone — it was revoked": "Этого доступа больше нет: он отозван",
  "Choose at least one thing this access may do": "Выберите хотя бы одно действие для этого доступа",
  "Code copied": "Код скопирован",
  "Webhooks": "Вебхуки",
  // budget-ok: button tooltip, no box
  "Send a test ping": "Отправить тестовый пинг",
  // budget-ok: button in a webhook row, row wraps
  "Test": "Проверить",
  "Endpoints": "Эндпоинты",
  // budget-ok: endpoint description cell, wraps
  "liveness + counts (no auth)": "живость и счётчики (без авторизации)",
  "Prometheus exposition": "экспозиция Prometheus",
  "nodes with status + counts": "ноды со статусом и счётчиками",
  "devices + last-handshake timing": "устройства и время последнего хендшейка",
  "all devices, per-node presence": "все устройства, присутствие по нодам",
  "fleet totals": "итоги по флоту",
  "Test it": "Проверить",
  "Command": "Команда",
  "Prometheus scrape config": "Конфиг сбора для Prometheus",
  "None — plain HTTP (behind a reverse proxy / Cloudflare)": "Нет — обычный HTTP (за обратным прокси / Cloudflare)",
  "Let's Encrypt (HTTP-01 — needs port 80 reachable)": "Let's Encrypt (HTTP-01 — нужен доступный порт 80)",
  "Let's Encrypt for this IP (needs port 80 reachable)": "Let's Encrypt для этого IP (нужен доступный порт 80)",
  "Let's Encrypt via Cloudflare DNS (no port 80; needs a token)": "Let's Encrypt через DNS Cloudflare (без порта 80; нужен токен)",
  "Cloudflare Origin certificate (15y — only valid behind Cloudflare)": "Сертификат Cloudflare Origin (15 лет — работает только за Cloudflare)",
  "Self-signed": "Самоподписанный",
  "127.0.0.1 — local only": "127.0.0.1 — только локально",
  "0.0.0.0 — any IP": "0.0.0.0 — любой IP",
  "Custom IP…": "Свой IP…",
  "Loopback isn't reachable with direct TLS": "Локальный адрес недоступен при прямом TLS",
  "*Loopback won't work with direct TLS.* The {which} terminates its own TLS and is reached *directly* — Cloudflare / clients connect straight to this box — so a `127.0.0.1` Listen IP isn't reachable from outside and fails publicly (Cloudflare shows *521*). Set the Listen IP to `0.0.0.0` (a public interface). Loopback is only correct *behind a reverse proxy* (TLS mode “None”). Save is disabled until this is fixed.":
    "*Локальный адрес не будет работать при прямом TLS.* {which} терминирует собственный TLS, и до него достучиваются *напрямую* — Cloudflare и клиенты подключаются прямо к этому серверу — поэтому адрес `127.0.0.1` в поле «IP для подключений» недоступен снаружи и публично не отвечает (Cloudflare показывает *521*). Укажите там `0.0.0.0` (публичный интерфейс). Локальный адрес уместен только *за обратным прокси* (режим TLS «Нет»). Сохранение заблокировано, пока это не исправлено.",

  "*Switching to direct TLS — a coordinated cutover.* The panel will terminate its *own* TLS on *{addr}* — with direct TLS the port comes from the *Public URL* (there is no separate internal port), so put the port clients reach in the URL and set the Listen IP to a *public* address (`0.0.0.0`). Your reverse proxy currently owns that port — *free it first* (stop nginx/Caddy there); the panel and the proxy can't both hold it. On Save the panel binds the new HTTPS address *alongside* the current one and you confirm from it — nodes then reach the panel directly. Nothing is dropped until you confirm.":
    "*Переход на прямой TLS — согласованная пересадка.* Панель будет терминировать *собственный* TLS на *{addr}* — при прямом TLS порт берётся из *публичного URL* (отдельного внутреннего порта нет), поэтому укажите в URL тот порт, на который приходят клиенты, а в поле «IP для подключений» — *публичный* адрес (`0.0.0.0`). Сейчас этот порт занят вашим обратным прокси — *сначала освободите его* (остановите там nginx/Caddy); панель и прокси не могут держать его вдвоём. При сохранении панель поднимет новый HTTPS-адрес *рядом* с текущим, и вы подтвердите переход уже с него — после этого ноды пойдут к панели напрямую. Пока вы не подтвердите, ничего не отключается.",
  "*Switching to a reverse proxy — a coordinated cutover.* The panel will serve *plain HTTP* on *{addr}* for your proxy to front. Behind a proxy the listen address is its own setting — an *Internal port* field appears below; set it and the Listen IP to `127.0.0.1`, and leave the Public URL as the address your proxy serves. Stand up nginx/Caddy to terminate TLS and `proxy_pass` to that address (sample below), then confirm — the panel keeps serving its current direct-TLS address until you do.":
    "*Переход на обратный прокси — согласованная пересадка.* Панель будет отдавать *обычный HTTP* на *{addr}*, а ваш прокси встанет перед ней. За прокси адрес прослушивания — отдельная настройка: ниже появится поле *Внутренний порт*; задайте его, а в поле «IP для подключений» укажите `127.0.0.1`, а публичный URL оставьте тем адресом, который отдаёт ваш прокси. Поднимите nginx/Caddy, чтобы он терминировал TLS и делал `proxy_pass` на этот адрес (пример ниже), затем подтвердите — до подтверждения панель продолжает отдавать свой нынешний адрес с прямым TLS.",
  "Cloudflare IP ranges": "Диапазоны IP Cloudflare",
  // budget-ok: button under a wrapping notice
  "Copy Cloudflare IP ranges": "Скопировать диапазоны IP Cloudflare",
  "Change cancelled — kept the current address.": "Изменение отменено — адрес остался прежним.",
  "Couldn't cancel the change.": "Не удалось отменить изменение.",
  // budget-ok: toast, wraps
  // budget-ok: lead-in line above a list
  "Cancel this change": "Отменить это изменение",
  // budget-ok: button in a notice, row wraps
  "Revert": "Откатить",
  "Certificate": "Сертификат",
  // budget-ok: field <label>, own line
  "Account email": "Email учётной записи",
  "admin@example.com": "admin@example.com",
  "Cloudflare API token": "API-токен Cloudflare",
  "Used for DNS-01 validation. Stored on the panel only; never sent to the browser. Enter \"-\" to clear.":
    "Используется для проверки DNS-01. Хранится только на панели и никогда не уходит в браузер. Введите «-», чтобы очистить.",
  "Cloudflare Origin CA token": "Токен Cloudflare Origin CA",
  "Requests a 15-year Cloudflare Origin certificate — valid *only* behind Cloudflare's proxy. Stored on the panel only. Enter \"-\" to clear.":
    "Запрашивает сертификат Cloudflare Origin на 15 лет — действителен *только* за прокси Cloudflare. Хранится только на панели. Введите «-», чтобы очистить.",
  // Private panel access (D28): the panel served on loopback, reached over an SSH tunnel. "Консоль"
  // is deliberately gone — the screen no longer uses that word in either language.
  "Panel access": "Доступ к панели",
  // Settings → Backup (js/backup.js). The words are shared with csqttPanel: «копия», never «архив», «экспорт», «дамп».
  "sec|Backup": "Резервная копия",   // Settings → Backup; bare «Backup» is a server's role («Резерв»)
  "Save a backup": "Сохранить копию",
  "Save the backup of {v1}": "Сохранить копию от {v1}",
  "One file with everything the panel knows. The panel can be brought back from it on this server, or set up again on a new one.": "Один файл со всем, что знает панель. Из него панель можно вернуть на этом сервере или поднять на новом.",
  "Copies on this server": "Копии на этом сервере",
  "The panel makes a copy every night and keeps the last {v1}. They help when something broke in the panel, but are lost together with the server.": "Панель сама делает копию каждую ночь и хранит последние {v1}. Они выручат, если что-то сломалось в панели, но пропадут вместе с сервером.",
  "Last night's copy was not made.": "Ночная копия не сделана.",
  "The list of copies could not be read.": "Не удалось прочитать список копий.",
  "None yet. The first one is made by itself, tonight at the latest.": "Пока ни одной. Первая появится сама, самое позднее этой ночью.",
  "In the backup": "В копии",
  "Not included": "Не войдёт",
  "subscriptions, routes, settings, traffic by day": "подписки, маршруты, настройки, трафик по дням",
  "the panel's sign-in and 2FA codes": "вход в панель и коды 2FA",
  "the nodes' own keys (they stay on the nodes)": "ключи самих нод (они остаются на нодах)",
  "the nodes' own keys, encrypted: they open with the panel's password or the encryption key": "ключи самих нод, зашифрованные: их открывает пароль панели или ключ шифрования",
  "graphs of the nodes' load, detailed traffic graphs older than {v1} days, downloaded lists of sites (a new server downloads them again)": "графики нагрузки нод, подробные графики трафика, которым больше {v1} дней, скачанные списки сайтов (новый сервер скачает их сам)",
  "Password on the file": "Пароль на файл",
  "With a password": "С паролем",
  "Without a password": "Без пароля",
  "Without the password nobody can open the backup, you included. A forgotten password cannot be recovered.": "Без пароля копию не откроет никто, и вы тоже. Восстановить забытый пароль нельзя.",
  "Whoever gets the file gets access to every node and device in it.": "Кто получит файл, получит доступ ко всем нодам и устройствам из него.",
  "At least {v1} characters": "Не меньше {v1} знаков",
  "pw|Show": "Показать",
  "pw|Hide": "Скрыть",
  "Keep the backup somewhere other than this server.": "Храните копию не на этом сервере.",
  "Keep the backup somewhere other than this server. Write down today's panel password or the encryption key too: on a new server, saved configs and subscription links cannot be opened without one of them.": "Храните копию не на этом сервере. Рядом запишите нынешний пароль от панели или ключ шифрования: на новом сервере без них не открыть сохранённые конфиги и ссылки подписок.",
  "{v1} is in your browser's downloads.": "{v1} в загрузках вашего браузера.",
  "The disk of the panel's server is too full for a backup.": "На диске сервера панели не хватает места для копии.",
  "A backup is being made already. Try again in a minute.": "Копия уже делается. Попробуйте через минуту.",
  "The panel's server has no working openssl, so it cannot set a password. Save the backup without one, or install openssl.": "На сервере панели не работает openssl, поэтому пароль поставить нельзя. Сохраните копию без пароля или установите openssl.",
  "This copy is damaged. Take another one.": "Эта копия повреждена. Возьмите другую.",
  "This copy is no longer there.": "Этой копии уже нет.",
  "The panel's address is being changed right now. Wait until that is done or cancel it, then restore.": "Сейчас меняется адрес панели. Дождитесь конца или отмените смену адреса, потом восстанавливайте.",
  "The panel's server is being updated or reinstalled right now. Try again when that is done.": "Сервер панели сейчас обновляется или переустанавливается. Попробуйте ещё раз, когда это закончится.",
  "Node {v1} is being transferred to another panel. Wait until that is done or cancel the transfer, then restore.": "Сервер {v1} сейчас переносится на другую панель. Дождитесь конца или отмените перенос, потом восстанавливайте.",
  "Node {v1} is being moved to another server or removed right now. Wait until that is done or cancel it on the node's page, then restore.": "Нода {v1} сейчас переносится на другой сервер или удаляется. Дождитесь конца или отмените это на странице ноды, потом восстанавливайте.",
  "Not saved: the panel is being restored from a backup and is about to restart. Wait a minute, then try again.": "Не сохранено: панель восстанавливается из резервной копии и сейчас перезапустится. Подождите минуту и повторите.",
  "The backup could not be made. The panel's log says why.": "Копию сделать не удалось. Причина записана в логе панели.",
  "the password must be {v1} to {v2} characters": "пароль должен быть от {v1} до {v2} знаков",
  "Restore from a backup": "Восстановить из копии",
  "Undo the restore": "Вернуть как было",
  "Put it back": "Вернуть",
  "Open": "Открыть",
  "Choose a file": "Выбрать файл",
  "Choose another file": "Выбрать другой файл",
  "Choose the file. First you will see what will change; nothing changes until you press Restore.": "Выберите файл. Сначала покажем, что изменится. До кнопки «Восстановить» ничего не меняется.",
  "Password of the backup": "Пароль от копии",
  "Checking the whole file. This can take a minute.": "Проверяем файл целиком. Это может занять минуту.",
  "Backup of *{v1}*, made by version {v2}. Nothing has changed yet.": "Копия от *{v1}*, сделана в версии {v2}. Пока ничего не изменилось.",
  "The panel as it was before the restore, *{v1}*. Nothing has changed yet.": "Панель, какой она была до восстановления, *{v1}*. Пока ничего не изменилось.",
  "Everything is already as in the backup.": "Всё уже так, как в копии.",
  "bk|Now": "Сейчас",
  "bk|show": "показать",
  "What will happen": "Что произойдёт",
  "and {v1} more": "и ещё {v1}",
  "restore|Interfaces and servers": "Интерфейсы и серверы",
  "restore|Routes": "Маршруты",
  "restore|Exits": "Выходы",
  "lose access: {v1}": "пропадут доступы: {v1}",
  "lose their way out through another node: {v1}": "потеряют выход через другую ноду: {v1}",
  "come back, but their users need new connections: {v1}": "вернутся, но их пользователям нужны новые подключения: {v1}",
  "keep running without this panel: {v1}": "останутся без этой панели: {v1}",
  "stay, switched off: {v1}": "останутся выключенными: {v1}",
  "stay on their nodes: {v1}": "останутся на своих нодах: {v1}",
  "have to be created again on the node's page, their devices may need new connections: {v1}": "нужно создать заново на странице ноды, их устройствам могут понадобиться новые подключения: {v1}",
  "will be gone: {v1}": "пропадут: {v1}",
  "will stop opening: {v1}": "перестанут открываться: {v1}",
  "will open again: {v1}": "снова будут открываться: {v1}",
  "get their earlier link back, the present one stops opening: {v1}": "вернётся прежняя ссылка, нынешняя перестанет открываться: {v1}",
  "Subscription links": "Ссылки подписок",
  "Nothing with a name of its own changes, only smaller things do. The restore puts them back as in the backup.": "По списку ничего не меняется, отличаются только мелочи. Восстановление вернёт их такими, как в копии.",
  "Encryption of saved configs was set up after this backup. Configs saved since then will be gone, and it has to be set up again.": "Шифрование сохранённых конфигов настроено после этой копии. Конфиги, сохранённые с тех пор, пропадут, и шифрование нужно будет настроить заново.",
  "The panel was restored from a backup. Its saved configs, QR codes and subscription links open with the old panel's password or the encryption key.": "Панель восстановлена из резервной копии. Её сохранённые конфиги, QR-коды и ссылки подписок открываются паролем старой панели или ключом шифрования.",
  "Works on the node in another way than in the backup: kept so": "На ноде работает не так, как в копии: оставлено как на ноде",
  "damaged": "повреждена",
  "{v1} more": "ещё {v1}",
  "will close: {v1}": "закроются: {v1}",
  "will open: {v1}": "откроются: {v1}",
  "come back: {v1}": "вернутся: {v1}",
  "change: {v1}": "изменятся: {v1}",
  "You will sign in again with this panel's password. Then the panel asks once for the old panel's password or the encryption key, to open the saved configs and subscription links.": "Придётся войти ещё раз, с паролем этой панели. Затем панель один раз спросит пароль старой панели или ключ шифрования, чтобы открыть сохранённые конфиги и ссылки подписок.",
  "The panel starts again and is away for some seconds. Nobody is disconnected by that.": "Панель перезапустится и пропадёт на несколько секунд. От этого никто не отключится.",
  "The panel's sign-in stays as it is now.": "Вход в панель останется прежним.",
  "The panel's sign-in, the activity history and everything in “Integrations” stay as they are now.": "Вход в панель, история действий и всё в разделе «Интеграции» останутся как сейчас.",
  "The panel's password": "Пароль от панели",
  "That is not the panel's password. Nothing has changed.": "Это не пароль от панели. Ничего не изменилось.",
  "Something changed on the panel while you were looking. Here is the new list.": "Пока вы смотрели, в панели что-то изменилось. Вот новый список.",
  "The panel is starting again. This page opens by itself in a moment.": "Панель перезапускается. Страница откроется сама.",
  "This takes longer than it should. If the panel cannot start with the backup, it puts everything back by itself. Leave this page open.": "Это дольше обычного. Если панель не сможет запуститься с копией, она сама вернёт всё как было. Не закрывайте страницу.",
  "Restored from the backup of {v1}.": "Восстановлено из копии от {v1}.",
  "The restore was undone: the panel is as it was on {v1}.": "Восстановление отменено: панель снова такая, какой была {v1}.",
  "The panel could not start with the backup of {v1}. Everything was put back as it was.": "Панель не смогла запуститься с копией от {v1}. Всё возвращено как было.",
  "The panel kept what was here before the restore: {v1}. You can go back to it.": "До восстановления панель сохранила, что было: {v1}. Можно вернуть.",
  "This is a csqttPanel backup. Restore it in csqttPanel.": "Это копия csqttPanel. Её восстанавливают в csqttPanel.",
  "This is not a swgPanel backup.": "Это не копия swgPanel.",
  "The file is damaged or was not downloaded completely. Use another backup.": "Файл повреждён или скачан не полностью. Возьмите другую копию.",
  "The backup was made by a newer version ({v1}). Update the panel first.": "Копия сделана в более новой версии ({v1}). Сначала обновите панель.",
  "Wrong password.": "Пароль не подошёл.",
  "The file is larger than {v1}: it is not a backup of this panel.": "Файл больше {v1}: это не копия этой панели.",
  "The disk of the panel's server is too full to restore.": "На диске сервера панели не хватает места, чтобы восстановить копию.",
  "A backup or a restore is under way. Try again in a minute.": "Уже идёт сохранение или восстановление. Попробуйте через минуту.",
  "The restore failed. The panel's log says why.": "Восстановить не вышло. Причина записана в логе панели.",
  "Nothing has changed.": "Ничего не изменилось.",
  "How to restore": "Как восстановить",
  "Check a backup beforehand: choose the file and look at the list. Nothing changes until you press “Restore”.": "Проверьте копию заранее: выберите файл и посмотрите список. До кнопки «Восстановить» ничего не меняется.",
  "I broke something": "Я что-то сломал",
  "Under “Copies on this server” press “Restore” next to the last good copy. If you have the copy as a file, press “Restore from a backup”.": "В «Копиях на этом сервере» нажмите «Восстановить» у последней хорошей копии. Если копия у вас в файле, нажмите «Восстановить из копии».",
  "Look at what will change and press “Restore”.": "Посмотрите, что изменится, и нажмите «Восстановить».",
  "Changed your mind: “Undo the restore”.": "Передумали: «Вернуть как было».",
  "The panel's server is gone, the new one has the same address": "Сервера панели больше нет, адрес у нового тот же",
  "If the old server is still alive, stop the panel on it.": "Если старый сервер ещё жив, выключите панель на нём.",
  "Point the domain at the new server.": "Направьте домен на новый сервер.",
  "Install the panel only, with the same address and port, and sign in.": "Установите только панель, с тем же адресом и портом, и войдите.",
  "“Restore from a backup”. The nodes come back by themselves within a minute, and users do nothing.": "«Восстановить из копии». Ноды вернутся сами за минуту, пользователям делать ничего не нужно.",
  "Sign in again: the panel asks for the old password or the encryption key, to open the saved configs.": "Войдите ещё раз: панель спросит старый пароль или ключ шифрования, чтобы открыть сохранённые конфиги.",
  "The new panel has another address": "У новой панели другой адрес",
  "The same, but without the domain.": "То же самое, но без домена.",
  "A minute after the restore this page shows a command. Run it on each node.": "Через минуту после восстановления эта страница покажет команду. Выполните её на каждой ноде.",
  "Users' connections lead to the nodes and go on working. Only subscription links have to be given out again, if they led to the old address.": "Подключения пользователей ведут на ноды и продолжат работать. Заново раздать придётся только ссылки подписок, если они вели на старый адрес.",
  "The server of a node is gone too, or it was the same server": "Сервера ноды тоже больше нет, или это был один сервер",
  "First bring the panel back, as described above.": "Сначала верните панель, как описано выше.",
  "Open the node, press “Restore or migrate” and run its command on the new server.": "Откройте ноду, нажмите «Восстановить/перенести» и выполните её команду на новом сервере.",
  "When the panel asks for the old password or the encryption key, enter it: the node's keys come back with it. Without it everyone on that node needs a new connection.": "Когда панель спросит старый пароль или ключ шифрования, введите его: с ним вернутся ключи ноды. Без него всем на этой ноде понадобится новое подключение.",
  "If connections lead to the server's address, not to a domain, and the address is new, give them out again.": "Если подключения ведут на адрес сервера, а не на домен, и адрес новый, раздайте их заново.",
  "Is a node's own server gone too? Then open the node and press “Restore or migrate”.": "Сервера самой ноды тоже нет? Тогда откройте ноду и нажмите «Восстановить/перенести».",
  "The old panel's certificate comes back too, so the nodes return by themselves. The browser will warn about it once, as it did on the old panel.": "Вернётся и сертификат старой панели, поэтому ноды найдут её сами. Браузер один раз предупредит о нём, как на старой панели.",
  "Nodes back: {v1} of {v2}": "Вернулось нод: {v1} из {v2}",
  "bk|connected": "на связи",
  "not back yet": "ещё не вернулась",
  "The others look for the panel at its old address. Run one command on each of them, it is the same for all:": "Остальные ищут панель по старому адресу. Выполните на каждой одну команду, она одинаковая для всех:",
  "Devices found on the nodes that are not in the backup: {v1}. They work and were added without a user.": "На нодах нашлись устройства, которых нет в копии: {v1}. Они работают и добавлены без пользователя.",
  "These devices worked until the restore, but in the backup they are blocked, their term is over or their traffic is used up, so they are off now: {v1}.": "До восстановления эти устройства работали, но в копии они заблокированы, их срок истёк или закончился трафик, поэтому сейчас они отключены: {v1}.",
  "These devices were off on their nodes and work again, as in the backup: {v1}. If you blocked or deleted one after the backup, do it again.": "Эти устройства были отключены на своих нодах и снова работают, как в копии: {v1}. Если вы заблокировали или удалили какое-то после копии, сделайте это ещё раз.",
  "Exits found on the nodes that are not in the backup. They are switched off, you can switch them on in “WARP & exits”.": "На нодах нашлись выходы, которых нет в копии. Они выключены, включить их можно в разделе «WARP и выходы».",
  "enter its settings again": "введите настройки заново",
  "Open ports that are not in the backup were closed: {v1}. If they are needed, open them again on their devices.": "Открытые порты, которых нет в копии, закрыты: {v1}. Если они нужны, откройте их снова у этих устройств.",
  "This exit was found on the node after a restore. Its settings are not in the backup: open it and enter them again.": "Этот выход найден на ноде после восстановления. Его настроек в копии нет: откройте его и введите их заново.",
  "Show": "Показать",
  "Found on the node, not in the backup": "Найдено на ноде, в копии его нет",
  "Its address belongs to a device found on the node": "Его адрес занят устройством, найденным на ноде",
  "the VK account for MRTT calls (it stays on its node)": "аккаунт VK для звонков MRTT (он остаётся на своей ноде)",
  "MRTT calls from the server: the backup does not know who gets them. Choose it again on {v1}.": "Звонки MRTT с сервера: в копии нет, кому их давать. Выберите заново на {v1}.",
  "Its name for MRTT calls is on another node now": "Её имя для звонков MRTT теперь на другой ноде",
  "Restored from a backup": "Восстановлено из резервной копии",
  "Undid a restore": "Восстановление отменено",
  "A restore did not start; everything was put back": "Панель не запустилась с копией, всё возвращено",
  "Saved a backup": "Сохранена резервная копия",
  "Saved a backup without a password": "Сохранена резервная копия без пароля",
  "Public panel address": "Публичный адрес панели",
  "Private panel access": "Приватный доступ к панели",
  "Access web panel via SSH tunnel": "Доступ к веб-панели через SSH-туннель",
  "Tunnel port": "Порт туннеля",
  "the panel already listens on port {v1} — pick a different, free port for the tunnel":
    "панель уже слушает порт {v1} — выберите для туннеля другой свободный порт",
  "Open the tunnel from your own machine:": "Откройте туннель со своей машины:",
  "SSH tunnel command": "команда SSH-туннеля",
  "Setting up private access…": "Настраиваем приватный доступ…",
  "Couldn't change private access.": "Не удалось изменить приватный доступ.",
  "Cancelled — the panel stays where it is.": "Отменено — панель осталась на прежнем адресе.",
  "Private access is off — the panel is on its public address again.":
    "Приватный доступ выключен — панель снова на публичном адресе.",
  "Private access is on — this address serves the nodes now. Carry on in the tab you confirmed from.":
    "Приватный доступ включён — этот адрес теперь обслуживает только ноды. Продолжайте во вкладке, где подтвердили.",
  "The tunnel wasn't confirmed in time, so the panel is still on its public address.":
    "Туннель не подтвердили вовремя, поэтому панель осталась на публичном адресе.",
  "Nothing has changed yet — open the tunnel and confirm you can reach the panel through it.":
    "Пока ничего не изменилось — откройте туннель и подтвердите, что панель через него доступна.",
  "Change private access on its own — save the address and certificate changes first, then turn the tunnel on.":
    "Меняйте приватный доступ отдельно — сначала сохраните адрес и сертификат, затем включайте туннель.",
  "A private-access change is still waiting to be confirmed — finish or cancel it in the tab that started it.":
    "Изменение приватного доступа ещё ждёт подтверждения — завершите или отмените его во вкладке, где оно начато.",
  "Open the panel through the tunnel to confirm ↗": "Открыть панель через туннель для подтверждения ↗",
  "When the tunnel is up, the panel will be accessible at {v1}": "Когда туннель поднят, панель будет доступна по адресу {v1}",
  "Put in the login and address you already use for SSH — `ssh_user` and `server_ip`.":
    "Подставьте логин и адрес, которыми вы уже пользуетесь для SSH, — `ssh_user` и `server_ip`.",
  "Your nodes and your browser reach this panel through the same door today. They don't have to. Serve the panel *on the server itself* and reach it over an SSH tunnel — the public address then keeps the fleet running while answering *nothing else*: every panel page, every operator API call and the integration API return `404` there.":
    "Сейчас ноды и ваш браузер приходят к панели в одну и ту же дверь. Так быть не обязано. Отдавайте панель *на самом сервере* и подключайтесь через SSH-туннель — публичный адрес продолжит обслуживать флот и не будет отвечать *ни на что другое*: все страницы панели, операторский API и интеграционный API вернут там `404`.",
  "*The panel will be served on `127.0.0.1:{v1}` on the server*, which nothing outside that machine can open. It is plain HTTP on purpose: the traffic never crosses a network, and a certificate issued for your panel's domain would only mis-name itself on a loopback address.":
    "*Панель будет отдаваться на `127.0.0.1:{v1}` на сервере* — снаружи этой машины её открыть нельзя. Это намеренно обычный HTTP: трафик не выходит в сеть, а сертификат, выписанный на домен панели, на localhost всё равно не совпал бы по имени.",
  "*The nodes are unaffected*: they keep dialling the public address, which keeps answering exactly the routes they use.":
    "*Ноды это не затрагивает*: они продолжают ходить на публичный адрес, который по-прежнему отвечает ровно на нужные им маршруты.",
  "*To close the door further*, restrict the public panel port in your firewall to the addresses your nodes connect from. The panel can't list them for you — it never sees a node's source address, and behind a proxy it would only see the proxy — so use the addresses you know. ⚠️ Get that list wrong and the fleet stops syncing, so change it while you can still watch the Nodes screen.":
    "*Чтобы закрыть дверь ещё плотнее*, ограничьте публичный порт панели в фаерволе адресами, с которых подключаются ноды. Панель не может составить этот список за вас — она не видит исходный адрес ноды, а за прокси видела бы только прокси, — поэтому используйте адреса, которые знаете сами. ⚠️ Ошибка в списке остановит синхронизацию флота, поэтому меняйте его, пока можете следить за экраном «Ноды».",
  "*This panel's container doesn't publish a port for this*, so a listener inside it would be unreachable — there is nothing to fill in here yet. *Re-run the Docker installer* to restage `docker-compose.yml` (it adds the port), then come back.":
    "*Контейнер этой панели не публикует для этого порт*, поэтому слушатель внутри него был бы недоступен — заполнять пока нечего. *Переустановите через Docker-инсталлятор*, чтобы он заново разложил `docker-compose.yml` (порт добавится), и вернитесь сюда.",
  "This port is set where this panel is deployed, not here — so there is nothing to pick. Change it in `.env` (`CONSOLE_PORT`) and re-run the Docker installer, or in the NixOS option, then come back.":
    "Этот порт задаётся там, где развёрнута панель, а не здесь — выбирать нечего. Измените его в `.env` (`CONSOLE_PORT`) и переустановите через Docker-инсталлятор, либо в опции NixOS, и вернитесь сюда.",
  "*Nothing has changed yet.* The panel is now served *both* here and through the tunnel — open it through the tunnel to prove you can reach it. Only then does this address stop serving the panel.":
    "*Пока ничего не изменилось.* Панель сейчас отдаётся *и* здесь, *и* через туннель — откройте её через туннель, чтобы подтвердить доступность. Только после этого текущий адрес перестанет её отдавать.",
  "Once it's confirmed, *this tab stops working*: this address will answer only what the nodes ask for. Carry on in the tunnelled one.":
    "После подтверждения *эта вкладка перестанет работать*: адрес будет отвечать только на запросы нод. Продолжайте в той, что открыта через туннель.",
  "Public URL": "Публичный URL",
  "https://panel.example.com  or  https://example.com/swgpanel": "https://panel.example.com  или  https://example.com/swgpanel",
  "Subscription address": "Адрес подписок",
  // ── Operator console door ─────────────────────────────────────────────────────────────────────
  // "Operator console" = операторская консоль — the panel's own UI as distinct from the node-sync
  // surface. "Дверь" is kept for the door metaphor the English leans on; it reads naturally here and
  // there is no established Russian term for a per-listener route policy.
  "If you don't, everything goes back on its own in *{n}s* — you cannot be locked out by not finishing.":
    "Если не подтвердите, через *{n} с* всё вернётся само — не доведя дело до конца, запереть себя снаружи невозможно.",
  "The console is served at {v1} again, and the panel's own address answers everything once more.":
    "Консоль снова обслуживается на {v1}, и собственный адрес панели опять отвечает на всё.",
  "Console address confirmed": "Адрес консоли подтверждён",
  "The operator console is served here now, and you're signed in. The panel's own address answers only what the nodes ask for — so close the other tab, it can't open the console any more.":
    "Операторская консоль теперь обслуживается здесь, и вы уже вошли. Собственный адрес панели отвечает только на то, что спрашивают ноды, — так что закройте ту вкладку, консоль она больше не откроет.",
  "https://sub.example.com  or  https://example.com/swgsub": "https://sub.example.com  или  https://example.com/swgsub",
  "*This panel's address is managed declaratively.* Its URL, listen address, mount path and certificate come from the configuration that built this machine, so they are shown here rather than edited here — change them there and rebuild. Everything the panel is *for* is unaffected: devices, interfaces, routing and subscriptions all work exactly as they do anywhere else.":
    "*Адрес этой панели задан декларативно.* Её URL, адрес прослушивания, путь монтирования и сертификат берутся из конфигурации, которая собрала эту машину, поэтому здесь они показаны, а не редактируются — измените их там и пересоберите. На то, *ради чего* панель существует, это не влияет: устройства, интерфейсы, маршрутизация и подписки работают ровно так же, как везде.",
  "Where this panel's address is set": "Где задаётся адрес этой панели",
  "These options carry what this panel is running right now — where it listens, the hostname it advertises, the path it is mounted at. Edit them in your configuration, rebuild, and this screen follows.":
    "В этих опциях — то, с чем панель работает прямо сейчас: где она слушает, какое имя хоста объявляет, по какому пути смонтирована. Измените их в своей конфигурации, пересоберите — и этот экран последует за ними.",
  "the panel's address options": "опции адреса панели",
  "Where a TLS terminator sends traffic": "Куда TLS-терминатор шлёт трафик",
  "Panel": "Панель",
  "Subscription page": "Страница подписок",
  "(inert until subscriptions are on)": "(бездействует, пока подписки выключены)",
  "This box's own node": "Нода этой машины",
  "(plain HTTP, never proxied)": "(обычный HTTP, не проксируется)",
  "Internal addresses on this host. Changing the public URL, the path or the certificate never moves them, so a proxy pointed here keeps working.":
    "Внутренние адреса на этой машине. Смена публичного URL, пути или сертификата их не двигает — прокси, настроенный сюда, продолжит работать.",
  "A sample configuration": "Пример конфигурации",
  "Two arrangements, both with this panel's own domain, path and port already filled in. Pick one, paste it beside the options above, and rebuild.":
    "Два варианта, в обоих уже подставлены домен, путь и порт этой панели. Выберите один, вставьте рядом с опциями выше и пересоберите.",
  "Terminate TLS in front of the panel": "Терминировать TLS перед панелью",
  "recommended": "рекомендуется",
  "the reverse-proxy configuration": "конфигурацию обратного прокси",
  "Two virtual hosts: the panel, and the subscription page — a *separate service* on its own port.":
    "Два виртуальных хоста: панель и страница подписок — *отдельный сервис* на своём порту.",
  "The subscription page is off. Turn it on in Subscriptions and give it `sub.domain`, and a virtual host for it appears here.":
    "Страница подписок выключена. Включите её в разделе «Подписки» и задайте `sub.domain` — виртуальный хост для неё появится здесь.",
  "Two virtual hosts: the panel, and the subscription page — a *separate service* on its own port. Subscriptions are on but the page has no address yet, so this gives it `{v1}`; change that to whatever you want to publish it as.":
    "Два виртуальных хоста: панель и страница подписок — *отдельный сервис* на своём порту. Подписки включены, но у страницы ещё нет адреса, поэтому здесь ей задан `{v1}` — замените на тот, под которым будете её публиковать.",
  "Leave the panel on its loopback address in this arrangement — the proxy is the only thing that should be reachable from outside.":
    "В этом варианте оставьте панель на loopback-адресе: снаружи должен быть доступен только прокси.",
  "Terminate TLS in the panel itself": "Терминировать TLS в самой панели",
  "no proxy": "без прокси",
  "the direct-TLS configuration": "конфигурацию прямого TLS",
  "The panel reads a certificate `security.acme` already manages and is reloaded when it renews. Declare the certificate itself however you validate it (HTTP-01, DNS-01) — but *don't set its `group`*: this module puts it in `swg` so the panel can read the key, and a second `group` fights it.":
    "Панель читает сертификат, которым уже управляет `security.acme`, и перечитывает его при обновлении. Сам сертификат объявите так, как проходите проверку (HTTP-01, DNS-01), но *не задавайте ему `group`*: модуль кладёт его в группу `swg`, чтобы панель могла прочитать ключ, и второй `group` этому мешает.",
  "The subscription page still needs its own terminator — it is a separate service on `{v1}`, and this option covers the panel only.":
    "Странице подписок всё равно нужен свой терминатор — это отдельный сервис на `{v1}`, а эта опция покрывает только панель.",
  "Existing certificate files (issued and renewed outside the panel)": "Готовые файлы сертификата (выпуск и продление — вне панели)",
  "Full-chain certificate": "Сертификат с полной цепочкой",
  "Private key": "Приватный ключ",
  "An absolute path on the panel host — the certificate with its chain. It must cover the panel's public address.": "Абсолютный путь на хосте панели — сертификат вместе с цепочкой. Он должен покрывать публичный адрес панели.",
  "Absolute path too, and the key must not have a passphrase. Both files are copied into place and re-checked every few hours, so a renewal written over them is picked up on its own. Leave both blank if a certificate is already installed and nothing here should touch it.": "Тоже абсолютный путь, и ключ должен быть без пароля. Оба файла копируются на место и перепроверяются каждые несколько часов, поэтому продление, записанное поверх них, подхватывается само. Оставьте оба поля пустыми, если сертификат уже установлен и трогать его не нужно.",
  "Subscription private key": "Приватный ключ подписок",
  "Only needed when the subscription page answers to a different name than the panel. Leave both blank and it is served the certificate above — which is what you want when the two share a hostname, or one certificate covers both.": "Нужно только если страница подписок отвечает на другое имя, чем панель. Оставьте оба поля пустыми — и ей отдадут сертификат выше, что и требуется, когда у них общее имя хоста или один сертификат покрывает оба.",
  "The subscription certificate needs BOTH paths — the full-chain certificate and its private key.": "Для сертификата подписок нужны ОБА пути — сертификат с полной цепочкой и приватный ключ к нему.",
  "The subscription certificate paths must be absolute (start with /) — they are read on the panel host, not in your browser.": "Пути к сертификату подписок должны быть абсолютными (начинаться с /) — они читаются на хосте панели, а не в браузере.",
  "Existing certificate files isn't available on Docker yet — mount your certificate over the panel's cert path instead (see docker-compose.yml).": "Готовые файлы сертификата пока недоступны в Docker — примонтируйте свой сертификат поверх пути к сертификату панели (см. docker-compose.yml).",
  "Existing certificate files needs BOTH paths — the full-chain certificate and its private key.": "Для готовых файлов сертификата нужны ОБА пути — сертификат с полной цепочкой и приватный ключ к нему.",
  "The certificate path must be absolute (start with /) — it is read on the panel host, not in your browser.": "Путь к сертификату должен быть абсолютным (начинаться с /) — он читается на хосте панели, а не в браузере.",
  "The private key path must be absolute (start with /) — it is read on the panel host, not in your browser.": "Путь к приватному ключу должен быть абсолютным (начинаться с /) — он читается на хосте панели, а не в браузере.",
  "Not set — give it sub.domain or sub.publicUrl": "Не задан — укажите sub.domain или sub.publicUrl",
  "Proxy to": "Прокси на",
  "This page's address comes from the configuration that built this machine — `services.swg-panel.sub.domain`, `sub.basePath`, `sub.publicUrl` and `sub.port`.":
    "Адрес этой страницы задаётся конфигурацией, которая собрала эту машину: `services.swg-panel.sub.domain`, `sub.basePath`, `sub.publicUrl` и `sub.port`.",
  "{v1} shows them beside a virtual host you can paste.": "{v1} показывает их рядом с готовым виртуальным хостом.",
  "This panel is managed declaratively, so its address and certificate belong to the configuration that built it, not to this screen. Edit them there and rebuild — nothing here was changed.":
    "Эта панель управляется декларативно, поэтому её адрес и сертификат принадлежат конфигурации, которая её собрала, а не этому экрану. Измените их там и пересоберите — здесь ничего не изменилось.",
  "Checking…": "Проверяю…",
  "Client configs → Encryption": "Конфиги клиентов → Шифрование",
  "*Escrow interface server keys* — each entry server seals its interface private key to your browser-held *Encryption Vault* key (the panel only ever stores ciphertext). Lets you *restore an interface cleanly after a full wipe / lost box*, with no client re-import. Off ⇒ a wiped node's interfaces can only be recreated with new keys, and every client on them re-imports.":
    "*Депонировать ключи серверов интерфейсов* — каждый входной сервер запечатывает приватный ключ своего интерфейса под ключом *хранилища шифрования*, который держит ваш браузер (панель хранит только шифротекст). Это позволяет *чисто восстановить интерфейс после полной очистки или потери сервера*, без повторного импорта у клиентов. Выключено ⇒ интерфейсы стёртой ноды можно пересоздать только с новыми ключами, и всем их клиентам придётся импортировать заново.",
  "Keep the Encryption Vault unlocked when you need to restore — releasing an escrowed key requires it.":
    "Держите хранилище шифрования открытым, когда нужно восстановление — без него депонированный ключ не выдать.",
  "Config encryption reset.": "Шифрование конфигов сброшено.",
  "Confirm password": "Подтвердите пароль",

  "Your *Encryption Vault* is configured — stored configs are wrapped automatically, and their QRs (and any subscription links) keep working across your password changes.":
    "Ваше *хранилище шифрования* настроено — сохранённые конфиги запечатываются автоматически, а их QR (и ссылки на подписки) продолжают работать при любых сменах пароля.",
  "The vault opens with your *panel password*, which follows every change you make in the panel. Your *encryption key* opens it too — that's what gets you back in if the panel password is ever reset on the server with *swg-passwd*, so keep a copy somewhere safe.":
    "Хранилище открывается вашим *паролем панели*, который следует за каждой сменой пароля в панели. Его открывает и ваш *ключ шифрования* — именно он вернёт вам доступ, если пароль панели однажды сбросят на сервере командой *swg-passwd*, так что храните копию в надёжном месте.",
  "Hide": "Скрыть",
  "Hide mesh (node-to-node relay) traffic": "Скрыть меш-трафик (между нодами)",
  "Show mesh (node-to-node relay) traffic": "Показать меш-трафик (между нодами)",
  // budget-ok: button in a notice, row wraps
  "Confirm & restart": "Подтвердить и перезапустить",
  "Disabling…": "Отключаю…",
  // budget-ok: button in a sheet foot with a grow spacer
  "Re-check": "Проверить снова",
  "Reset encryption": "Сбросить шифрование",
  "Reset encryption…": "Сбросить шифрование…",
  "Show encryption key": "Показать ключ шифрования",
  "Set up the encryption key above first.": "Сначала настройте ключ шифрования выше.",
  "Enter your panel password to unlock the encryption key.": "Введите пароль панели, чтобы открыть ключ шифрования.",
  "Panel password (unlocks the encryption key)": "Пароль панели (открывает ключ шифрования)",
  // budget-ok: switch label, own line
  "Unlock to enable escrow": "Откройте хранилище, чтобы включить депонирование",
  "No changes to save.": "Сохранять нечего.",
  "Remove": "Удалить",
  // §1.4: the × on a provider-list row can only ever drop a PIN — a rule is what keeps a list, and the button
  // is disabled while one names it. «Открепить», not «убрать»: nothing is deleted, it just stops being held.
  "Unpin list from the fleet": "Открепить список от флота",
  "Unpin": "Открепить",
  "Stop keeping *{v1}* {v2} on *every node*? No rule uses it, so each node drops it on the next sync. You can pin it again from the catalog any time.":
    "Перестать держать *{v1}* {v2} на *всех нодах*? Он не используется ни одним правилом, поэтому каждая нода уберёт его при следующей синхронизации. Закрепить снова можно в любой момент из каталога.",
  "*Panel settings*": "*Настройки панели*",
  // budget-ok: tab label, tabs size to content
  "Routing": "Маршрутизация",
  "Blocking": "Блокировки",
  "Provider lists": "Списки провайдера",
  "{v1} can't run here": "не работают здесь: {v1}",
  "matching {v1}": "сопоставляет {v1}",
  "This node matches at most {v1} of a pattern — this one is {v2} and would be dropped.":
    "Эта нода сопоставляет не более {v1} шаблона — здесь {v2}, остальное будет отброшено.",
  "Custom lists": "Свои списки",
  "Delete this list": "Удалить этот список",
  // budget-ok: empty state, own block
  "Loading block lists…": "Загружаю списки блокировок…",
  "Delete category · ": "Удалить категорию · ",
  "Delete category": "Удалить категорию",
  "Removes this custom category and its lists. It's deleted from the panel when you Save, and nodes stop filtering it on their next sync. You'd have to recreate it to bring it back.":
    "Убирает эту свою категорию вместе с её списками. Из панели она удалится при сохранении, а ноды перестанут её фильтровать на следующей синхронизации. Чтобы вернуть, придётся создать заново.",
  "A category you created": "Категория, созданная вами",
  "Total entries across this category’s lists": "Всего записей во всех списках этой категории",
  "Matched by IP — works in every mode": "Совпадает по IP — работает в любом режиме",
  "No lists yet": "Списков пока нет",
  "Turn this category on automatically for every new interface (still toggled per interface)":
    "Включать эту категорию автоматически на каждом новом интерфейсе (на самом интерфейсе её всё равно можно выключить)",
  "See what's in this list": "Посмотреть, что в списке",
  "Remove this list from the category": "Убрать этот список из категории",
  "No lists yet — use *+ Add list* above to add one.": "Списков пока нет — нажмите *+ Добавить список* выше.",
  "Delete this custom category": "Удалить эту свою категорию",
  "Block categories": "Категории блокировок",
  "New category": "Новая категория",
  "Which forks appear in the *{v1}* picker when you add a proxy to a node, and each fork's colour. Unticking one only *hides it from that list* — it never touches proxies you've already deployed. {v2}":
    "Какие форки показываются в списке *{v1}*, когда вы добавляете прокси на ноду, и какого цвета каждый форк. Снятая галочка только *убирает форк из этого списка* — она никак не трогает уже развёрнутые прокси. {v2}",
  "Auto-update schedule": "Расписание автообновления",
  "The panel checks each deployed proxy's fork for a newer release and, if there is one, updates the binary and restarts the proxy automatically. A restart briefly drops that proxy's clients, so pick a *quiet hour*. (The panel stages the update; each node applies it on its next sync.) A fork held on a version is skipped. WDTT and csqtt servers are not on this schedule: they follow the panel's own build when the panel updates.":
    "Панель проверяет форк каждого развёрнутого прокси на новый релиз и, если он есть, сама обновляет бинарник и перезапускает прокси. Перезапуск ненадолго отключает клиентов этого прокси, поэтому выберите *тихий час*. (Панель готовит обновление; каждая нода применяет его на своей следующей синхронизации.) Форк, удерживаемый на версии, пропускается. Серверы WDTT и csqtt не входят в это расписание: они следуют сборке самой панели, когда обновляется панель.",
  "How often": "Как часто",
  "Every day": "Каждый день",

  "Every 2 days": "Каждые 2 дня",
  "Every 3 days": "Каждые 3 дня",
  "Every week": "Раз в неделю",
  "Off — no auto-updates": "Выкл — без автообновлений",
  "At (panel time)": "В (время панели)",
  "At (node-local time)": "В (местное время ноды)",
  "Check for updates": "Проверить обновления",
  // budget-ok: button in a toolbar with a grow spacer
  "Check client rosters": "Проверить реестры клиентов",
  // budget-ok: field <label>, own line
  "Fallback VK call link": "Запасная ссылка на звонок VK",
  // «Connection title» (card connection-titles): the title an app gives a connection imported by link or QR
  "Connection title": "Название подключения",
  "How an app names a connection added by link or QR code. The title is made from the current names each time a link is shown; connections already added stay as they are.": "Как приложение назовёт подключение, добавленное по ссылке или QR-коду. Название собирается из текущих имён каждый раз, когда показывается ссылка; уже добавленные подключения не меняются.",
  "Device · interface": "Устройство · интерфейс",
  "Custom…": "Своё…",
  "Apps that can't read a title, such as AmneziaWG and WireGuard, name the connection themselves.": "Приложения, которые не умеют читать название, например AmneziaWG и WireGuard, называют подключение сами.",
  "Custom title": "Своё название",
  "Empty — no title": "Пусто — без названия",
  "User": "Пользователь",
  "Interface": "Интерфейс",
  "Tap to insert. “Device” is the device's title, or its user's name when it has none. Longer than 40 characters is cut.": "Нажмите, чтобы вставить. «Устройство» — название устройства, а если его нет — имя пользователя. Длиннее 40 символов обрезается.",
  "Example:": "Пример:",
  "“{v1}”": "«{v1}»",
  "no title — the app names the connection as before": "без названия — приложение назовёт подключение как раньше",
  "{v1} — the first device": "{v1} — первое устройство",
  "No devices yet — the example appears with the first one.": "Устройств пока нет — пример появится с первым.",
  "Connection title → {v1}": "Название подключения → {v1}",
  "https://vk.com/call/join/…": "https://vk.com/call/join/…",
  "*Curated* presets are always available — recommended, ready-to-route lists the panel maintains and resolves itself, with nothing to enable. Turn on any public *provider* below to also search its raw catalog; the panel fetches it so its lists appear in the picker. Turning one off hides its lists and *stops* anything already routed from it until you turn it back on.":
    "*Отобранные* наборы доступны всегда — рекомендованные, готовые к маршрутизации списки, которые панель ведёт и собирает сама; включать нечего. Включите любого публичного *провайдера* ниже, чтобы искать ещё и по его сырому каталогу; панель его скачает, и его списки появятся в выборе. Выключение провайдера прячет его списки и *останавливает* всё, что уже из него маршрутизируется, пока вы не включите его снова.",
  "Retry": "Повторить",
  "Loading providers…": "Загружаю провайдеров…",
  "Custom-list tag colour": "Цвет тега своих списков",
  "The block-list feeds that fill the *Blocking* tab's content categories (ads, malware, adult, and so on). Core feeds are on by default; turn on any extra feed to add its lists to the Blocking picker. Turning one off hides its lists and *deactivates* anything already filtering from it until you re-enable it. Each feed keeps its own tag colour.":
    "Источники списков блокировок, которые наполняют контент-категории вкладки *Блокировки* (реклама, вредоносное, взрослое и так далее). Основные источники включены по умолчанию; включите любой дополнительный, чтобы его списки появились в выборе блокировок. Выключение прячет его списки и *деактивирует* всё, что уже по ним фильтруется, пока вы не включите его снова. У каждого источника свой цвет тега.",
  // budget-ok: section heading, own line
  "Update schedule": "Расписание обновления",
  "When each node re-fetches its lists. Refreshing briefly reloads the node's match sets, which clients can feel — so schedule it for a *quiet hour*. (A failed fetch retries on the next sync; existing lists keep working meanwhile.)":
    "Когда каждая нода заново скачивает свои списки. Обновление ненадолго перезагружает наборы сопоставления на ноде, и клиенты могут это почувствовать — поэтому ставьте его на *тихий час*. (Неудачная загрузка повторится на следующей синхронизации; пока что работают прежние списки.)",
  "Continuous (rolling ": "Непрерывно (скользящее ",
  "Reset": "Сбросить",
  "Device health detection": "Определение состояния устройств",
  // budget-ok: section heading, own line
  "Defaults": "Значения по умолчанию",
  "https://8.8.8.8/dns-query, 1.1.1.1": "https://8.8.8.8/dns-query, 1.1.1.1",
  // budget-ok: section heading, own line
  "Key escrow & recovery": "Депонирование ключей и восстановление",
  "Authentication": "Вход в панель",
  // Settings section names — the rail is a narrow left column, so these stay short.
  "Routing & Blocking": "Маршрутизация",
  "Geo data providers": "Провайдеры гео-данных",
  "Integrations": "Интеграции",

  // ── Settings → Logs (docs/LOGS-PLAN.md §1) ──
  // «Логи», not «Журналы»: it is the word the operator types into a search and says out loud. The five levels
  // are plural nouns where English is ("Errors" = what is kept), and their own keys: «Выкл» or «Инфо» elsewhere
  // in the panel are different words.
  "Logs": "Логи",
  "Logging": "Логирование",
  "Logging — {v1}": "Логирование — {v1}",
  "Logging — off: swg's stored logs are deleted": "Логирование — выкл: сохранённые логи swg удаляются",
  "How much the panel and every node write to their logs. One level for the whole fleet.":
    "Сколько панель и каждая нода пишут в свои логи. Один уровень на весь флот.",
  "Log level": "Уровень логирования",
  "log|Off": "Выкл",
  "log|Errors": "Ошибки",
  "log|Warnings": "Предупреждения",
  "log|Info": "Инфо",
  "log|Debug": "Отладка",
  "lvl|err": "ошиб",
  "lvl|warn": "пред",
  "lvl|info": "инфо",
  "lvl|debug": "отлад",
  "Only failures: something that did not apply, start or sync.":
    "Только сбои: то, что не применилось, не запустилось или не синхронизировалось.",
  "Failures, and anything degraded, retrying or falling back.":
    "Сбои, а также всё, что работает с деградацией, повторяет попытку или переключилось на запасной вариант.",
  "Also every change of state: an interface coming up, a device added, a route installed. The default.":
    "Плюс каждое изменение состояния: интерфейс поднялся, устройство добавлено, маршрут установлен. По умолчанию.",
  "Everything, including each routing pass and every site your users open.":
    "Всё, включая каждый проход маршрутизации и каждый сайт, который открывают ваши пользователи.",
  // what Off deletes and what it cannot, per kind of server (q189 DN-2 / NLH-2)
  "swg's own logs are deleted, and nothing more is kept in them. A server's system journal keeps what it already holds — the kernel's P2P guard lines, with users' addresses, among them.":
    "Собственные логи swg удаляются, и больше в них ничего не сохраняется. Системный журнал сервера хранит то, что в нём уже есть, — в том числе строки защиты от P2P из ядра с адресами пользователей.",
  "On bare metal, a turn proxy, relay or WDTT / csqtt server not restarted since the update still writes there.":
    "На железе turn-прокси, ретранслятор или сервер WDTT / csqtt, не перезапущенный после обновления, продолжает писать туда.",
  "In Docker, each container's own log keeps its lines until the container is recreated; a turn container started before Off goes on logging until its next start.":
    "В Docker собственный лог каждого контейнера хранит свои строки, пока контейнер не пересоздадут; turn-контейнер, запущенный до «Выкл», продолжает писать лог до следующего запуска.",
  "On NixOS, a node's container logs to the host's system journal, which keeps those lines; a turn container started before Off goes on logging until its next start.":
    "В NixOS контейнер ноды пишет в системный журнал хоста, и тот хранит эти строки; turn-контейнер, запущенный до «Выкл», продолжает писать лог до следующего запуска.",
  "Failure details go blank: when something breaks, the panel can't say why.":
    "Подробности сбоев пропадают: если что-то сломается, панель не сможет сказать почему.",
  "Turn off debugging after": "Выключить отладку через",
  "24 hours": "24 часа",
  "debug|never": "никогда",
  "{v1} left": "осталось {v1}",
  "{v1} h {v2} min": "{v1} ч {v2} мин",
  "Debug stays on until you pick another level.": "Отладка останется включённой, пока вы не выберете другой уровень.",
  "Then logging goes back to {v1}.": "Затем уровень вернётся к «{v1}».",
  "Turn proxies, WireGuard interfaces and other third-party services pick up a change the next time they restart.":
    "Turn-прокси, интерфейсы WireGuard и другие сторонние службы подхватят изменение при следующем перезапуске.",
  // Settings → Logs, the disk budget table
  "Disk budget": "Место на диске",
  "How much disk swg's logs may take on each server. When the budget is full, the oldest lines go first.":
    "Сколько места на диске могут занимать логи swg на каждом сервере. Когда лимит заполнен, первыми удаляются самые старые строки.",
  "At least {v1} MB": "Не меньше {v1} МБ",
  "Filter by server…": "Фильтр по серверу…",
  "Server": "Сервер",
  "Budget": "Лимит",
  "Used": "Занято",
  "Holds": "Хранит",
  "State": "Состояние",
  "MB": "МБ",
  "Budget for {v1}, MB": "Лимит для {v1}, МБ",
  "{v1} MB": "{v1} МБ",
  "{v1} h": "{v1} ч",
  "{v1} days": "{v1} дн.",
  "Nothing has been removed yet: every line since then is kept": "Пока ничего не удалено: хранятся все строки с этой даты",
  "No server matches “{q}”.": "Нет серверов по запросу «{q}».",
  "System journal": "Системный журнал",
  "On NixOS the panel has no root helper here, so its lines stay in the system journal and its limits.":
    "На NixOS у панели нет root-помощника, поэтому её строки остаются в системном журнале и в его лимитах.",
  "Not reporting — it applies the budget when it is back.": "Не на связи — применит лимит, когда вернётся.",
  "Waiting": "Ожидание",
  "The panel's root helper reports within a few seconds of starting.": "Root-помощник панели сообщает данные через несколько секунд после запуска.",
  "Update the node": "Обновите ноду",
  "This node's build is too old to keep a log budget. Update it to apply one.":
    "Сборка ноды слишком старая для лимита логов. Обновите ноду, чтобы он применился.",
  "Not supported": "Не поддерживается",
  "Not applied": "Не применён",
  "This server's journald has no namespaces, so swg's logs cannot have a budget of their own here.":
    "journald на этом сервере не поддерживает пространства имён, поэтому у логов swg здесь не может быть своего лимита.",
  "The budget could not be applied ({v1}). It is tried again every minute.": "Лимит не удалось применить ({v1}). Попытка повторяется каждую минуту.",
  "Not reporting — the figures are from its last report.": "Не на связи — цифры из последнего отчёта.",
  "Pending": "Применяется",
  "The root helper applies it within 10 seconds.": "Root-помощник применит его в течение 10 секунд.",
  "Applies on the node's next sync.": "Применится при следующей синхронизации.",
  "Applied": "Применён",
  "Relays, turn proxies and WDTT / csqtt servers join the budget the next time they restart.":
    "Ретрансляторы, turn-прокси и серверы WDTT / csqtt войдут в лимит при своём следующем перезапуске.",
  "Kernel messages (the P2P guard, network interfaces) and WireGuard interfaces' own start and stop lines stay in the system journal, outside the budget.":
    "Сообщения ядра (защита от P2P, сетевые интерфейсы) и строки запуска и остановки интерфейсов WireGuard остаются в системном журнале, вне лимита.",
  "In docker the budget holds swg's own log files and the containers a node launches; each container's own docker log (10 MB × 3) is not counted.":
    "В docker лимит распространяется на файлы логов swg и на контейнеры, которые запускает нода; собственный docker-лог каждого контейнера (10 МБ × 3) не учитывается.",
  "log budget → {v1} MB": "лимит логов → {v1} МБ",

  // ── Settings → Logs, the live viewer (docs/LOGS-PLAN.md §5) ──
  "Live logs": "Логи онлайн",
  "Start live log": "Запустить логи",
  "Servers": "Серверы",
  "Panel and {n}": "Панель и {n}",
  "Node service": "Служба ноды",
  "Relays": "Релеи",
  "Firewall and kernel": "Фаервол и ядро",
  "Root helper": "Root-помощник",
  "Updates": "Обновления",
  "Smart DNS": "Умный DNS",
  "SNI classifier": "Классификатор SNI",
  "P2P guard": "Защита от P2P",
  "Starting": "Запускается",
  "Asked: a server starts sending within a sync or two.": "Запрошено: строки придут через синхронизацию-две.",
  "No answer": "Нет ответа",
  "Asked, but nothing came back. Check that the server syncs and runs a current build.":
    "Запрос отправлен, но ответа нет. Проверьте, что сервер синхронизируется и работает на актуальной сборке.",
  "This node's build is too old for the live viewer. Update it to see its logs.":
    "Сборка этой ноды слишком старая для просмотра логов. Обновите её, чтобы видеть её логи.",
  "Not reporting — nothing can be read until it is back.": "Не на связи — читать нечего, пока она не вернётся.",
  "Logging is off": "Логи выключены",
  "Logging is off, so nothing is stored to read. Pick a level above to see lines.":
    "Логирование выключено, поэтому ничего не сохраняется. Выберите уровень выше, чтобы видеть строки.",
  "No access yet": "Пока нет доступа",
  "The panel reads its own journal once it restarts after the update that added it to systemd-journal.":
    "Панель сможет читать свой журнал после перезапуска, следующего за обновлением, которое добавило её в группу systemd-journal.",
  "Nothing to read": "Читать нечего",
  "None of the chosen sources is on these servers.": "На этих серверах нет ни одного из выбранных источников.",
  "Clock off": "Сдвиг часов",
  "These servers' clocks differ from the panel's. Their lines are shown on the panel's clock.":
    "Часы этих серверов расходятся с часами панели. Их строки показаны по часам панели.",
  "Not on docker": "Нет в docker",
  "A docker node has no host journal to read these from: {v1}.": "У ноды в docker нет журнала хоста, откуда их читать: {v1}.",
  "and {n} more": "и ещё {n}",
  "{v1} lines skipped — narrow the sources or raise the filter": "Пропущено строк: {v1} — сузьте источники или поднимите фильтр",
  "Resumed — some lines before this may be missing": "Возобновлено — часть строк до этого могла пропасть",
  "Pick at least one server and one source.": "Выберите хотя бы один сервер и один источник.",
  "Four log viewers are open already. Close one, or wait a few seconds for a closed tab's to lapse.":
    "Уже открыто четыре просмотра логов. Закройте один или подождите несколько секунд, пока истечёт просмотр закрытой вкладки.",
  "Logging is off, so nothing is stored to read.": "Логирование выключено, поэтому ничего не сохраняется.",
  "Waiting for lines…": "Ждём строки…",
  "None of the chosen servers can be watched. Pick again.": "Ни один из выбранных серверов нельзя смотреть. Выберите заново.",
  "Nothing matches the filter.": "Под фильтр ничего не подходит.",
  "Times are this browser's, on the panel's clock": "Время — в часовом поясе браузера, по часам панели",
  "Full screen": "Во весь экран",
  "Levels shown": "Уровни",
  "Search the lines…": "Поиск по строкам…",
  "Back to the newest lines, following": "Вернуться к новым строкам и следить дальше",
  "Hold the list still": "Остановить список",
  "Resume · {n} new": "Далее · +{n}",
  "Resume": "Продолжить",
  "Pause": "Пауза",
  "Wrap": "Перенос",
  "Paused — {v1} lines held": "Пауза — строк: {v1}",
  "{v1} of the last {v2} lines": "{v1} из последних {v2} строк",
  "Shown full screen — Esc returns it here.": "Открыто во весь экран — Esc вернёт сюда.",

  // ── Settings → Logs, the source dropdowns and the bar ──
  "Nodes": "Ноды",
  "All": "Все",
  "All servers": "Все серверы",
  "All shown": "Все найденные",
  "Find…": "Найти…",
  "Search…": "Поиск…",
  "Nothing matches “{q}”.": "Ничего не найдено по «{q}».",
  "Panel service": "Служба панели",
  "the whole kernel log": "весь журнал ядра",
  "All of them (none reported yet)": "Все (пока ни одного)",
  "Live": "Онлайн",
  "Paused": "На паузе",
  "Not connected": "Нет связи",
  "Wrap long lines": "Переносить строки",
  "Clear the list": "Очистить список",
  "Stop live log (Esc)": "Остановить логи (Esc)",
  "Leave full screen (Esc)": "Свернуть (Esc)",
  "The lines shown": "Показанные строки",
  "{v1} lines, as a text file — at once; keys and tokens are not masked": "Строк: {v1}, текстовым файлом — сразу; ключи и токены не скрываются",
  "{v1} sources are chosen, and a viewer follows {v2} at most. Choose fewer, or tick a whole group — it counts as one.":
    "Выбрано источников: {v1}, а просмотр следит не больше чем за {v2}. Выберите меньше или отметьте группу целиком — она считается за один.",
  "A time range…": "За период…",

  // ── Settings → Logs, a time range downloaded as one file (docs/LOGS-PLAN.md §26) ──
  "Every line of a time range from these servers, as one file": "Все строки за период с этих серверов — одним файлом",
  "Download a time range": "Скачать логи за период",
  "Time range": "Период",
  "15 min": "15 мин",
  "7 days": "7 дней",
  "From {servers}: {sources}, at {levels}.": "{servers}; {sources}; уровни: {levels}.",
  "The servers, sources and levels chosen above. Each server's share is the 50 MB divided between them; over its share a server gives the newest part.":
    "Серверы, источники и уровни, выбранные выше. 50 МБ делятся между серверами поровну; если строк больше доли, сервер отдаёт самые новые.",
  "Mask keys and tokens": "Скрыть ключи и токены",
  "WireGuard keys, Bearer and API tokens become [key] or [redacted].": "Ключи WireGuard, Bearer- и API-токены заменяются на [key] или [redacted].",
  "Make the file": "Собрать файл",
  "Pick a start before the end, at most 31 days apart.": "Начало должно быть раньше конца, не дальше 31 дня.",
  "Two downloads are being made already. Wait for one to finish.": "Уже собираются два файла. Дождитесь, пока один будет готов.",
  "This download is gone: made files are kept for {n} min. Make it again.": "Этого файла уже нет: готовые файлы хранятся {n} мин. Соберите его заново.",
  "Pick at least one server, one source and one level.": "Выберите хотя бы один сервер, один источник и один уровень.",
  "The panel did not answer. Try again.": "Панель не ответила. Попробуйте ещё раз.",
  // the panel's own answers on the log routes — read by the viewer's code and by swg-noded, shown on no screen of the
  // SPA (the viewer words its own sentences by `code`); translated so a srvText() of them never prints English
  "{v1} log viewers are open already": "уже открыто просмотров логов: {v1}",
  "{v1} downloads are being made already": "уже собирается файлов: {v1}",
  "cannot spool the download: {v1}": "не удалось сохранить файл для скачивания: {v1}",
  "no such download": "такого файла нет",
  "no such download (made files are kept {v1} min)": "такого файла нет (готовые файлы хранятся {v1} мин)",
  "no such request": "такого запроса нет",
  "no such viewer": "такого просмотра нет",
  "nodes and sources are lists": "серверы и источники должны быть списками",
  "nodes, sources and levels are lists": "серверы, источники и уровни должны быть списками",
  "pick at least one server and one source": "выберите хотя бы один сервер и один источник",
  "pick at least one server, one source and one level": "выберите хотя бы один сервер, один источник и один уровень",
  "since and until are times in seconds": "since и until — время в секундах",
  "the range must end after it starts, and span 31 days at most": "конец промежутка должен быть позже начала, а сам он — не длиннее 31 дня",
  "invalid body": "неверное тело запроса",
  "busy — send it again": "занято — отправьте ещё раз",
  "not this request's key": "ключ не от этого запроса",
  "bad part number": "неверный номер части",
  "parts must come in order": "части должны идти по порядку",
  "this server's part is closed": "часть этого сервера уже закрыта",
  "the panel cannot spool it": "панель не может сохранить эту часть",
  "log_level must be off, error, warning or info": "log_level: off, error, warning или info",
  "log_debug must be 0, 3600, 86400 or -1": "log_debug: 0, 3600, 86400 или -1",
  // {v3} is "N servers" through PLURALS gen|server: «из 1 сервера», «из 21 сервера», «из 5 серверов»
  "Reading {v1}: waiting on {v2} of {v3}.": "Читаем {v1}: ждём {v2} из {v3}.",
  "Waiting on {v2} of {v3}": "Ждём {v2} из {v3}",
  "Making the file…": "Собираем файл…",
  "Ready: {v1} lines, {v2}.": "Готово: строк — {v1}, {v2}.",
  "The file could not be made: {v1}": "Не удалось собрать файл: {v1}",
  "Save the file": "Сохранить файл",
  "Not the whole range from every server — the file's first lines say which and why.":
    "Не со всех серверов есть весь период — в начале файла сказано, с каких и почему.",
  "Kept on the panel for {n} min after each save.": "Файл хранится {n} мин после каждого сохранения.",
  "Make the file now": "Собрать сейчас",
  "Make the file from the servers that have answered; the rest are left out": "Собрать файл из ответивших серверов; остальные не войдут",
  "range|Done": "Готово",
  "Read and sent: its part of the range is in the file.": "Прочитано и отправлено: его часть периода есть в файле.",
  "Reading": "Читает",
  "Reading its logs, at low priority. A full log takes a few seconds.": "Читает свои логи с низким приоритетом. Полный лог — несколько секунд.",
  "Asked": "Запрошено",
  "Asked: a server starts within a sync or two.": "Запрошено: сервер начнёт через синхронизацию-две.",
  "Left out": "Не вошёл",
  "The file was made before it finished.": "Файл собран раньше, чем он закончил.",
  "This node's build is too old for range downloads. Update it to include its logs.":
    "Сборка этой ноды слишком старая для скачивания за период. Обновите её, чтобы её логи вошли в файл.",
  "It stopped answering while it read, or ran past the 10-minute limit.": "Перестал отвечать во время чтения или не уложился в 10 минут.",
  "Newest part only": "Только новые строки",
  "Its share of the 50 MB was full, so the file has the end of its range. Narrow the range or the servers for the rest.":
    "Его доля из 50 МБ заполнилась, поэтому в файле конец периода. Чтобы получить остальное, сузьте период или список серверов.",
  "This node's live logs": "Логи этой ноды онлайн",
  "These turn proxies' live logs": "Логи этих turn-прокси онлайн",
  "Panel log budget → {v1} MB": "Лимит логов панели → {v1} МБ",
  "{v1}: the log budget must be at least {v2} MB": "{v1}: лимит логов должен быть не меньше {v2} МБ",
  "The log budget must be a whole number of MB, at least {v1}.": "Лимит логов — целое число МБ, не меньше {v1}.",
  "Change the panel username and password — applied on *{v1}*. Changing either takes effect immediately and you'll be asked to sign in again. Changing the password also re-keys your *Encryption Vault* in place, so stored configs and subscription links keep working (no re-issue).":
    "Смена логина и пароля панели — применяется по кнопке *{v1}*. Любое из изменений действует сразу, и вас попросят войти заново. Смена пароля также перевыпускает ключ вашего *хранилища шифрования* на месте, поэтому сохранённые конфиги и ссылки на подписки продолжают работать (перевыпуск не нужен).",
  "required to confirm a change": "нужен для подтверждения изменения",
  "Client configs": "Конфиги клиентов",
  "Store client configs": "Хранить конфиги клиентов",
  // budget-ok: <select> option, sizes to content
  "Keep encrypted configs — QRs re-viewable anytime": "Хранить зашифрованные конфиги — QR можно открыть в любой момент",
  // budget-ok: <select> option, sizes to content
  "Keep nothing — QR shown once": "Ничего не хранить — QR показывается один раз",
  "Subscriptions": "Подписки",
  "Encryption": "Шифрование",
  "A shareable, themed, mobile page per user showing their QRs. The page's private keys ride in the URL *fragment* and are never sent to the panel — nothing readable is stored on the server. Treat each user's URL as a credential (whoever holds it holds that user's configs). A separate *swg-sub* service serves the page; configure it here and install it on the panel host.":
    "Отдельная страница для каждого пользователя с его QR кодами и конфигами, которой можно поделиться. Приватные ключи завёрнуты во *фрагменте* URL и никогда не уходят на панель — на сервере не хранится ничего читаемого. Относитесь к ссылке каждого пользователя как к учётным данным (у кого ссылка, у того и конфиги). Страницу отдаёт отдельная служба *swg-sub*; настройте её здесь и установите на хосте панели.",
  "Enable subscriptions": "Включить подписки",
  "Off — the subscription page is blocked entirely": "Выкл — страница подписки полностью закрыта",
  // budget-ok: <select> option, sizes to content
  "On — per-user subscription URLs are served": "Вкл — ссылки подписок выдаются для каждого пользователя",
  "Off returns 404 for every subscription URL, regardless of the rest.": "В положении «выкл» любая ссылка подписки отвечает 404, независимо от остального.",
  "When you create a user, mint their subscription link automatically, in the background (user creation stays instant). Needs the encryption key unlocked at that moment; otherwise the link is created the next time you open that user with the key unlocked.":
    "При создании пользователя сразу выпускать его ссылку на подписку в фоне (создание пользователя остаётся мгновенным). В этот момент нужен открытый ключ шифрования; иначе ссылка создастся, когда вы в следующий раз откроете этого пользователя с открытым ключом.",
  "Access expiry": "Срок доступа",
  // budget-ok: field <label>, own line
  "Warn before expiry (days)": "Предупреждать до истечения (дней)",

  // budget-ok: field hint, wraps
  "Default: 3 (0 = warn only once expired)": "По умолчанию 3 (0 = предупреждать только после истечения)",
  "Address & certificate": "Адрес и сертификат",
  "Languages": "Языки",
  "Offered on the subscription page": "Предлагаются на странице подписки",
  "Load this language by default": "Загружать этот язык по умолчанию",
  "Which languages the page offers. With just one enabled, it hides the selector and loads that language; the *default* is what loads first when several are offered.":
    "Какие языки предлагает страница. Если включён только один, переключатель скрывается и грузится сразу он; *язык по умолчанию* — тот, что открывается первым, когда языков несколько.",
  "The panel's accent colour — button borders, checkboxes, focus rings, the throughput \"down\" series and the live / hour / day / week / month chart tabs all follow it. A separate colour for each mode; switch *Light / Dark / Auto* from the sun / moon button in the header.":
    "Акцентный цвет панели — ему следуют рамки кнопок, чекбоксы, кольца фокуса, серия «приём» на графиках трафика и вкладки «сейчас / час / сутки / неделя / месяц». Для каждой темы свой цвет; переключить *Светлую / Тёмную / Авто* можно кнопкой солнца или луны в шапке.",
  "Interface theme": "Тема интерфейса",
  "Display": "Отображение",
  "Throughput perspective": "Точка зрения на трафик",
  "Throughput units": "Единицы скорости",
  "Bits — Mbit/s, like a speed test": "Биты — Мбит/с, как в спидтесте",
  "Bytes — MB/s, what the node counts": "Байты — МБ/с, как считает нода",
  "How every speed in the panel is written. The same measurement either way — bits are 8× the number, and are what speed tests, ISP plans and router pages quote. Totals are always in bytes.":
    "Как записывается любая скорость в панели. Измерение одно и то же — в битах число в 8 раз больше, и именно биты называют спидтесты, тарифы и страницы роутеров. Итоговые объёмы всегда в байтах.",
  "Data": "Данные",
  "Days are counted in": "Сутки считаются по поясу",
  "This server's zone ({v1})": "Пояс этого сервера ({v1})",
  "This server's zone": "Пояс этого сервера",
  "{v1} (this browser's zone)": "{v1} (пояс этого браузера)",
  "Where each day starts and ends — for traffic totals, the charts and the turn-proxy update hour. Changing it shifts the charts' earlier points by the difference until they scroll out (up to 33 days).":
    "Где начинаются и кончаются сутки — для итогов трафика, графиков и часа обновления turn-прокси. После смены пояса прежние точки графиков сдвинутся на разницу, пока не уйдут из окна (до 33 дней).",
  "This server no longer has {v1}, so days are counted in its own zone. Pick another zone and save.":
    "На этом сервере больше нет пояса {v1}, поэтому сутки считаются по его собственному поясу. Выберите другой пояс и сохраните.",
  "This server has no time zone called {v1}. Pick one from the list.": "На этом сервере нет часового пояса {v1}. Выберите пояс из списка.",
  "The traffic ledger is not running: {v1}": "Учёт трафика не работает: {v1}",
  "from and to must be dates, YYYY-MM-DD": "from и to должны быть датами в формате ГГГГ-ММ-ДД",
  "from must not be after to": "from не может быть позже to",
  "from and to must include a day between 1970 and today": "from и to должны захватывать хотя бы один день между 1970 годом и сегодняшним",
  "range must be today, 7d, 30d, month, all or custom": "range должен быть today, 7d, 30d, month, all или custom",
  "by must be peer, user or slot": "by должен быть peer, user или slot",
  "since and window must be integers": "since и window должны быть целыми числами",
  "The traffic history is being written; try again in a moment": "История трафика сейчас записывается; повторите через мгновение",
  "The charts keep {v1} days: a custom window can start on {v2} at the earliest": "Графики хранят {v1} дня: свой период может начинаться не раньше {v2}",
  // Custom on the Overview (P3): the rail's date window, Top talkers on the traffic ledger.
  "The charts go back to {v1}.": "Графики начинаются с {v1}",
  "each on all their servers": "каждый — на всех своих серверах",
  "handed on": "передано",
  "The traffic totals could not be loaded.": "Не удалось загрузить итоги трафика.",
  "since {v1}": "с {v1}",
  // Traffic totals (P2): the window control, the Total cell's bubble, the peer and user views, Settings → Display → Data.
  "This month": "Этот месяц",
  "Last 30 days": "Последние 30 дней",
  "range|Custom": "Свой период",
  "From": "С",
  "To": "По",
  "The start is after the end.": "Начало позже конца.",
  "The start is after today.": "Начало позже сегодняшнего дня.",
  "Traffic — graph and devices": "Трафик — график и устройства",
  "Traffic totals are off — Settings → Display says why.": "Учёт трафика выключен — причина указана в Настройки → Отображение.",
  "Lifetime": "За всё время",
  "Nothing counted yet.": "Пока ничего не посчитано.",
  "Includes devices no longer theirs (deleted or handed on): {n}": "Включает устройства, которые им больше не принадлежат (удалены или переданы): {n}",
  "The whole device — including what it carried for an earlier owner.": "Всё устройство — включая то, что оно передало для прежнего владельца.",
  "This device's total across all its connections — every row of it repeats it.":
    "Итог устройства по всем его подключениям — он повторяется в каждой его строке.",
  "The whole device, not only the connections this filter shows.":
    "Всё устройство, а не только подключения, которые показывает этот фильтр.",
  "On {v1} now: {v2} — since the interface came up": "Сейчас на {v1}: {v2} — с момента поднятия интерфейса",
  "No traffic in this window.": "За этот период трафика нет.",
  "Traffic": "Трафик",
  "A server this traffic crosses was not reporting for part of the window: what it carried meanwhile lands in the column where it reported again.":
    "Сервер, через который идёт этот трафик, часть периода не отвечал: переданное за это время попадает в столбец, когда он снова вышел на связь.",
  "The graph could not be loaded.": "Не удалось загрузить график.",
  "Open this user's traffic — graph and devices": "Открыть трафик пользователя — график и устройства",
  "deleted": "удалено",
  "Its traffic from before the handover is still this user's": "Трафик до передачи по-прежнему считается за этим пользователем",
  "now {v1}'s": "теперь у {v1}",
  "unassigned": "без владельца",
  "Devices · {n}": "Устройства · {n}",
  "({n} no longer theirs)": "(больше не принадлежат: {n})",
  "No devices yet": "Устройств пока нет",
  "Add a device for this user and its traffic appears here.": "Добавьте пользователю устройство — его трафик появится здесь.",
  "5 minutes": "5 минут",
  "15 minutes": "15 минут",
  "1 hour": "1 час",
  "1 day": "1 день",
  "Infinite history": "Бесконечная история",
  "History resolution": "Детализация истории",
  "How much detail the per-device traffic graphs can show. Finer costs more disk. A change applies from the next day — today keeps the detail it started with.":
    "Насколько подробными могут быть графики трафика устройств. Чем подробнее, тем больше места на диске. Изменение действует со следующих суток — сегодняшние сохраняют прежнюю детализацию.",
  "Could not read how much disk the traffic history uses.": "Не удалось узнать, сколько места занимает история трафика.",
  "Measuring the traffic history…": "Измеряем историю трафика…",
  "Traffic totals are off, so nothing is being counted: {v1}": "Учёт трафика выключен, поэтому ничего не считается: {v1}",
  "Traffic history uses {v1} in {v2} ({v3} free on that disk).": "История трафика занимает {v1} в {v2} (свободно на этом диске: {v3}).",
  "At {v1} resolution and {v2} active devices it will grow by about {v3} a day ({v4} a year) — an estimate until a full day is recorded.":
    "При детализации {v1} и {v2} активных устройствах она будет расти примерно на {v3} в сутки ({v4} в год) — это оценка, пока не записаны полные сутки.",
  "At {v1} resolution and {v2} active devices it grows by about {v3} a day ({v4} a year).":
    "При детализации {v1} и {v2} активных устройствах она растёт примерно на {v3} в сутки ({v4} в год).",
  "Turn off infinite history?": "Выключить бесконечную историю?",
  "Turn off": "Выключить",
  "Infinite history — on": "Бесконечная история — включена",
  "Infinite history — off: detail older than 33 days is deleted":
    "Бесконечная история — выключена: детализация старше 33 дней удаляется",
  "The detail is kept for the last 33 days; totals for any period are always kept.":
    "Детализация хранится за последние 33 дня; итоги за любой период хранятся всегда.",
  "Keep every device's detailed traffic — at the history resolution below — for ever. Turn this off to keep that detail for the last 33 days only; totals for any period are always kept.":
    "Хранить подробный трафик каждого устройства — с детализацией, заданной ниже, — всегда. Выключите, чтобы хранить эту детализацию только за последние 33 дня; итоги за любой период хранятся всегда.",
  "The panel will keep the traffic detail — each day's figures at the history resolution — for the last 33 days only. When you save, older detail is deleted and cannot be recovered. Totals for any period are kept — a day further back still shows, as one figure for the whole day.":
    "Панель будет хранить детализацию трафика — цифры каждого дня с заданной детализацией истории — только за последние 33 дня. При сохранении более старая детализация удаляется без возможности восстановления. Итоги за любой период сохраняются — более давний день по-прежнему виден одной цифрой за весь день.",
  "The panel will keep the traffic detail — each day's figures at the history resolution — for the last 33 days only. When you save, the detail of {v1} older days — {v2} — is deleted and cannot be recovered. Totals for any period are kept — a day further back still shows, as one figure for the whole day.":
    "Панель будет хранить детализацию трафика — цифры каждого дня с заданной детализацией истории — только за последние 33 дня. При сохранении детализация более старых дней (дней: {v1}, {v2}) удаляется без возможности восстановления. Итоги за любой период сохраняются — более давний день по-прежнему виден одной цифрой за весь день.",
  "The panel will keep the traffic detail — each day's figures at the history resolution — for the last 33 days only. None is older than that yet, so nothing is deleted when you save; from then on, each day's detail is deleted once it is 33 days old. Totals for any period are kept.":
    "Панель будет хранить детализацию трафика — цифры каждого дня с заданной детализацией истории — только за последние 33 дня. Более старой пока нет, поэтому при сохранении ничего не удаляется; дальше детализация каждого дня удаляется, когда ему исполняется 33 дня. Итоги за любой период сохраняются.",
  "History resolution → {v1}, from the next day": "Детализация истории → {v1}, со следующих суток",
  "id is required, by must be peer, user or group": "нужен id, а by должен быть peer, user или group",
  "No such group": "Такой группы нет",
  "Nodes — what the node downloads / uploads": "Ноды — что нода принимает / отдаёт",
  "Devices — what the client downloads / uploads": "Устройства — что принимает / отдаёт клиент",
  "Which way ↓/↑ are labelled across the panel. Same numbers, swapped arrows.": "Как по всей панели подписаны ↓ и ↑. Числа те же, стрелки меняются местами.",
  "Local networks": "Локальные сети",
  "A full mesh links every pair of nodes: every leg is measured and a new forward target works at once, but each node carries one link per other node. On demand links only the pairs a forward or a smart rule routes over, and removes a link nothing has used for an hour.": "Полный меш связывает каждую пару нод: измеряется каждое плечо, и новая цель пересылки работает сразу, но на каждой ноде держится по линку до каждой другой. «По требованию» связывает только пары, через которые идёт пересылка или умное правило, и удаляет линк, которым никто не пользуется час.",
  "This fleet is linked on demand now.": "Сейчас ноды этого флота связываются по требованию.",
  "Every pair in this fleet is linked now.": "Сейчас связана каждая пара нод этого флота.",
  "Full mesh": "Полный меш",
  "On demand": "По требованию",
  "Auto": "Авто",
  "Auto — a full mesh up to {v1} nodes, on demand above": "Авто — полный меш до {v1} нод, больше — по требованию",
  "The private network each node sits on. Its clients reach it unless it is closed on that node — nobody sets this up, it is what routing does.":
    "Частная сеть, в которой стоит каждая нода. Её клиенты попадают туда, пока это не закрыто на самой ноде: это никто не настраивал, так работает маршрутизация.",
  "No node reports sitting on a private network.": "Ни одна нода не сообщает, что стоит в частной сети.",
  "state|open": "открыта",
  "state|closed": "закрыта",
  "state|can't close": "не умеет закрывать",
  "state|closing": "закрывается",
  "This user's networks": "Сети этого пользователя",
  "Shared with this user": "Открыты этому пользователю",
  "Open to everyone on the node": "Открыты всем на ноде",
  "The node's own local network": "Локальная сеть самой ноды",
  "behind their own device {v1}": "за собственным устройством {v1}",
  "shared by {v1}": "доступ открыт пользователем {v1}",
  "shared by {v1} until {date}": "доступ открыт пользователем {v1} до {date}",
  "via": "через",
  // ⚠️ "prep|on", not "on": the catalog already carries "on" meaning ENABLED ("вкл"), later in the file, and a duplicate
  // key in an object literal silently wins — the bubble's "X on <node>" rendered as "вкл" until this was disambiguated.
  "prep|on": "на",
  "filter|All": "Все",
  "Can be reached by": "Кому доступны",
  "Private": "Личное",
  "This device is Private, so these networks are its owner's alone. Turn Private off in the device's own settings to share them.":
    "Устройство помечено как личное, поэтому эти сети доступны только владельцу. Чтобы поделиться, снимите «Личное» в настройках устройства.",
  "Only this user's own devices reach it and the networks behind it": "Доступ только с других устройств этого пользователя",
  "Everyone on this node can open connections to devices here, except Private ones, which only their user's own devices reach. Private here: {n}":
    "Все на этой ноде могут открывать соединения с устройствами здесь, кроме личных — к ним есть доступ только с устройств того же пользователя. Личных здесь: {n}",
  "This device has no owner yet, so nobody reaches these networks. Assign it to a user, or turn Private off.":
    "У устройства ещё нет владельца, поэтому эти сети недоступны никому. Назначьте его пользователю или снимите «Личное».",
  "Any device on this node can open connections to devices here, except the ones marked Private — only their user's own devices reach those.":
    "Любое устройство на этой ноде может открывать соединения с устройствами здесь, кроме помеченных как личные — к ним есть доступ только с устройств того же пользователя.",
  "Not enforced on {node} — it runs an older version, or hasn't reported yet. Devices there still reach this one.":
    "Не действует на {node} — там старая версия или нода ещё не отчиталась. Устройства на ней по-прежнему имеют доступ к этому устройству.",
  "{by} carries {p} on {node}, and connecting this device there would take it over. Remove that network from this device first, or choose another node.":
    "{by} обслуживает {p} на {node}, и подключение этого устройства там перехватит эту сеть. Сначала уберите сеть из этого устройства или выберите другую ноду.",
  "{v1} is already carried on this node by another device — connecting this one there would take it over":
    "{v1} на этой ноде уже обслуживает другое устройство — подключение этого устройства там перехватит эту сеть",
  "Not enforced for {iface} on {node} — the device has no user, so every device there still reaches it.":
    "Не действует для {iface} на {node} — у устройства нет пользователя, поэтому все устройства там по-прежнему имеют к нему доступ.",
  "Not enforced for {iface} on {node} — this server build can't prove which address the device has, so every device there still reaches it.":
    "Не действует для {iface} на {node} — эта сборка сервера не может подтвердить адрес устройства, поэтому все устройства там по-прежнему имеют к нему доступ.",
  "Not enforced over RAW for {iface} on {node} — this server build can't prove which device connected over RAW, so while this one connects over RAW every device there still reaches it.":
    "Через RAW не действует для {iface} на {node} — эта сборка сервера не может подтвердить, какое устройство подключилось через RAW, поэтому, пока это устройство подключено через RAW, все устройства там имеют к нему доступ.",
  "not over RAW": "не через RAW",
  "AppArmor's wg-quick profile on this node won't read the exit's config (Ubuntu 25.04+). Update the node, or let that profile read the exits directory.":
    "Профиль AppArmor для wg-quick на этой ноде не даёт прочитать конфигурацию выхода (Ubuntu 25.04+). Обновите ноду или разрешите этому профилю читать каталог выходов.",
  "Saving this opens it again.":
    "После сохранения доступ снова откроется.",
  "The device opens to everyone on {nodes}.":
    "Устройство станет доступно всем на {nodes}.",
  "The device opens as its interface allows.":
    "Устройство станет доступно так, как разрешает интерфейс.",
  "The networks behind it open to everyone on the node.":
    "Сети за ним станут доступны всем на ноде.",
  "The networks behind it open to {who}.":
    "Сети за ним станут доступны: {who}.",
  "The networks behind it stay with this user's own devices.":
    "Сети за ним останутся доступны только устройствам этого пользователя.",
  "tag|private": "личное",
  "tag|router": "роутер",
  "Router — several devices share this address": "Роутер — за этим адресом несколько устройств",
  "Torrents are still blocked connection by connection, but one device's torrent no longer cuts the other devices' VPNs, calls and games. The cost: an encrypted torrent behind it with DHT off gets through.": "Торренты по-прежнему блокируются соединение за соединением, но торрент одного устройства больше не обрывает VPN, звонки и игры остальных. Цена: зашифрованный торрент за ним с выключенным DHT проходит.",
  "Several devices share this address — the torrent guard never cuts it as a whole": "За этим адресом несколько устройств — защита от торрентов не отрезает его целиком",
  "Several devices behind one router? Mark that device as a router — one device's torrent then no longer cuts the others.": "Несколько устройств за одним роутером? Отметьте это устройство как роутер — тогда торрент одного устройства больше не обрывает остальные.",
  "Marked as a router": "Отмечен как роутер",
  "Router mark removed": "Отметка роутера снята",
  "Only this user's own devices reach it and the networks behind it — not the people they share a group with, and not everyone on the node, whatever the interface allows.":
    "Доступ только с других устройств этого же пользователя — ни участникам его групп, ни всем на ноде, что бы ни разрешал интерфейс.",
  "Shared with": "Кому открыты",
  "owner: {v1}": "владелец: {v1}",
  "Who reaches the networks behind this device": "Кому доступны сети за этим устройством",
  "Anyone on {v1}": "Любой на {v1}",
  "Only {v1}'s devices": "Только устройства {v1}",
  "Only its owner's devices": "Только устройства владельца",
  "group · {v1}": "группа · {v1}",
  "Blocked — nothing reaches these through it.": "Заблокировано — через него сюда никто не попадёт.",
  "Offline — nothing reaches these until it reconnects.": "Не в сети — пока не подключится, сюда никто не попадёт.",
  "{v1} can't restrict who reaches a network, so it carries these for nobody.":
    "{v1} не умеет ограничивать доступ к сети, поэтому держит их ни для кого.",
  "{v1} ({v2} online)": "{v1} ({v2} онлайн)",
  "Can reach {v1} online now": "Сейчас доступно {v1}",
  "Can reach {v1}, none online": "Доступно {v1}, никто не онлайн",
  "until {date}": "до {date}",
  "Not in this user's routing — they can't reach it": "Нет в маршрутах пользователя — он туда не попадёт",
  "Routing unknown — this device's build doesn't say": "Маршруты неизвестны — сборка устройства их не сообщает",
  "Display in panel": "Показывать в панели",
  "Hide these and close them on every node": "Скрыть их и закрыть на всех нодах",
  "Show these again — each node's own switch then decides who reaches it": "Снова показывать их — дальше доступ решает переключатель на самой ноде",
  "Node local networks — shown in the panel": "Локальные сети нод — показаны в панели",
  "Trusted sources": "Доверенные источники",
  "Addresses the port-scan guard never flags. A management box that reaches many servers looks like a scanner to it — name it here to leave it alone. One IP or range a line; a bare IP means that one host. Everything else is still checked.": "Адреса, которые защита от сканов портов никогда не помечает. Управляющий сервер, обращающийся ко множеству серверов, выглядит для неё как сканер — укажите его здесь, чтобы не трогать. По одному IP или диапазону в строке; одиночный IP — это один хост. Всё остальное по-прежнему проверяется.",
  "Port-scan guard — trusted sources updated": "Защита от сканов портов — доверенные источники обновлены",
  "Not a valid IPv4 address or range: {v1}": "Неверный IPv4-адрес или диапазон: {v1}",
  "Too broad for a never-flag list (use /16 or narrower): {v1}": "Слишком широкий диапазон для списка исключений (используйте /16 или уже): {v1}",
  "Too many trusted sources — {v1} over the limit of 256.": "Слишком много доверенных источников — на {v1} больше лимита в 256.",
  // ── the Never-block list (docs/NEVER-BLOCK-AND-PORT-RULES-PLAN.md A.5) ──
  "Never block": "Не блокировать",
  "Never blocked by any block list, on every interface and node — and still routed by your routing rules. Your own Block rules and the abuse protections are not affected. Addresses come out of every address list; site names out of the site lists, on Force-DNS and Hybrid SNI. A name and an address are separate: a site name does not unblock an address an address list holds, and an address stays blocked by a site list while a blocked site resolves to it — list both when you need both. One site name, IP or range a line.":
    "Никакой список блокировок не блокирует их — ни на одном интерфейсе и ни на одной ноде, — а маршрутизируются они по вашим правилам, как прежде. Ваши собственные правила «Заблокировать» и защита от злоупотреблений не затрагиваются. Адреса убираются из всех списков адресов, имена сайтов — из списков сайтов, в Force-DNS и Hybrid SNI. Имя и адрес — разные записи: имя сайта не разблокирует адрес, который держит список адресов, а адрес остаётся заблокированным списком сайтов, пока в него разрешается заблокированный сайт, — если нужно и то и другое, добавьте оба. Одно имя, IP или диапазон на строку.",
  "Not taken — site names and IPv4 addresses or ranges (/8 or narrower) only: {v1}": "Не принято — только имена сайтов и IPv4-адреса или диапазоны (/8 или уже): {v1}",
  "To stop the port-scan guard flagging one of your own machines, use Trusted sources (Settings → Network).": "Чтобы защита от сканов портов не отмечала вашу собственную машину, используйте «Доверенные источники» (Настройки → Сеть).",
  "Never-block list updated": "Список «Не блокировать» обновлён",
  "Ports the torrent filter never cuts": "Порты, которые фильтр торрентов не отрезает",
  "Ports the torrent filter never cuts — updated": "Порты, которые фильтр торрентов не отрезает, — обновлены",
  "Ports the torrent filter never cuts → no exceptions": "Порты, которые фильтр торрентов не отрезает → без исключений",
  "These ports": "Эти порты",
  "No exceptions": "Без исключений",
  "While a device is flagged, all of its connections to ports from 1024 up are treated like its torrents — its VPN, calls and games too.":
    "Пока устройство отмечено, все его соединения на порты от 1024 и выше обрабатываются как его торренты — включая VPN, звонки и игры.",
  "A device the torrent filter has flagged keeps its connections to these ports — its VPN, calls, games. Torrents are still blocked by what they send, on every port. A node can keep its own list (Settings → Network → the node → Filters & abuse). Ports and ranges, comma-separated.": "Устройство, отмеченное фильтром торрентов, сохраняет соединения на эти порты — свой VPN, звонки, игры. Торренты по-прежнему блокируются по содержимому на любом порту. У ноды может быть свой список (Настройки → Сеть → нода → Фильтры и ограничения). Порты и диапазоны через запятую.",
  "Reset to defaults": "Вернуть по умолчанию",
  "The fleet's list": "Общий список",
  "This node's own list": "Свой список ноды",
  "never-cut ports → the fleet's list": "неотрезаемые порты → общий список",
  "never-cut ports → no exceptions": "неотрезаемые порты → без исключений",
  "never-cut ports → {v1}": "неотрезаемые порты → {v1}",
  "set in Settings → Geo data providers → Blocking.": "задаётся в Настройки → Провайдеры гео-данных → Блокировки.",
  "Not a port or a port range (1-65535): {v1}": "Не порт и не диапазон портов (1-65535): {v1}",
  "Keep at least one port, or choose No exceptions.": "Оставьте хотя бы один порт или выберите «Без исключений».",
  "No exceptions for the torrent filter needs a node update — until then this node keeps its built-in never-cut ports":
    "Для «Без исключений» в фильтре торрентов ноду нужно обновить — до тех пор она оставляет встроенный список неотрезаемых портов",
  "Ports on the list: {v1} — encrypted torrents get through on them.": "Портов в списке: {v1} — на них зашифрованные торренты проходят.",
  "Too many entries — at most {v1}.": "Слишком много записей — не больше {v1}.",
  "Sites and addresses on the Never-block list (Settings → Geo data providers → Blocking) are taken out of these lists here.": "Сайты и адреса из списка «Не блокировать» (Настройки → Провайдеры гео-данных → Блокировки) здесь убираются из этих списков.",
  "Sites on the Never-block list (Settings → Geo data providers → Blocking) are taken out of these lists here.": "Сайты из списка «Не блокировать» (Настройки → Провайдеры гео-данных → Блокировки) здесь убираются из этих списков.",
  "Addresses on the Never-block list (Settings → Geo data providers → Blocking) are taken out of these lists here.": "Адреса из списка «Не блокировать» (Настройки → Провайдеры гео-данных → Блокировки) здесь убираются из этих списков.",
  "Never block takes site names and IPv4 addresses or ranges — not {v1}": "«Не блокировать» принимает имена сайтов и IPv4-адреса или диапазоны — не {v1}",
  "Too broad for the Never-block list (use /8 or narrower): {v1}": "Слишком широкий диапазон для списка «Не блокировать» (используйте /8 или уже): {v1}",
  "Too many entries on the Never-block list — {v1} over the limit of {v2}.": "Слишком много записей в списке «Не блокировать» — на {v1} больше лимита {v2}.",
  "the Never-block list's site names need a node update — until then block lists still block them here (its addresses already work)":
    "для имён сайтов из списка «Не блокировать» нужно обновить ноду — пока списки блокировок здесь их по-прежнему блокируют (адреса уже работают)",
  "Mesh links — {v1}": "Связи в меше — {v1}",
  "Node local networks — hidden, and closed on every node": "Локальные сети нод — скрыты и закрыты на всех нодах",
  "Node uploads — compressed": "Отправка с нод — со сжатием",
  "Node uploads — sent uncompressed": "Отправка с нод — без сжатия",
  "Node uploads": "Отправка с нод",
  "Compress": "Сжимать",
  "Nodes gzip the state they send each sync": "Ноды сжимают (gzip) состояние, которое отправляют при каждой синхронизации",
  "Each node sends its state to the panel every few seconds. Compressed, that is about a third of the bytes, for a little CPU on the node. Worth it when the panel's inbound traffic is limited or paid for. Nodes older than this panel send it uncompressed.": "Каждая нода отправляет панели своё состояние раз в несколько секунд. Со сжатием это примерно треть байтов ценой небольшой нагрузки на процессор ноды. Имеет смысл, если входящий трафик панели ограничен или платный. Ноды старше этой панели отправляют без сжатия.",
  "Status timing": "Тайминги статусов",
  // budget-ok: field <label>, own line
  "Node stale after (s)": "Нода считается молчащей через (с)",
  // budget-ok: field hint, wraps
  "No sync for this long → the node shows stale.": "Нет синхронизации столько времени → нода показывается как молчащая.",
  "Device grace window (s)": "Окно ожидания для устройства (с)",
  "A device stays \"online\" this long after its last handshake.":
    "Устройство считается «онлайн» столько времени после последнего хендшейка.",
  "Overview lists": "Списки на обзоре",
  // budget-ok: field hint, wraps
  "Number of rows in the Top talkers list (max 50).": "Сколько строк показывать в списке самых активных (не больше 50).",
  "Number of categories in the Top destinations list (max 50).": "Сколько категорий показывать в списке направлений (не больше 50).",
  "Title": "Название",
  "e.g. Streaming": "например, Стриминг",
  // the field takes six kinds now; enumerating them in a label is a list that grows with every one
  "Addresses, domains and patterns": "Адреса, домены и шаблоны",
  "Domains match their subdomains too; IPs / CIDRs directly; an *AS number* (e.g. AS62041) resolves to that provider's IP ranges. Patterns work here exactly as they do in a rule.":
    "Домены совпадают вместе со своими поддоменами; IP и CIDR — напрямую; *номер AS* (например AS62041) разворачивается в диапазоны IP этого провайдера. Шаблоны работают здесь так же, как в правиле.",
  "Mesh subnet": "Подсеть меша",
  "Mesh port": "Порт меша",
  "Interface name prefix": "Префикс имени интерфейса",
  // budget-ok: button beside a wide input
  "Generate a set": "Сгенерировать набор",
  "Clear (auto)": "Очистить (авто)",
  "Two-factor authentication disabled.": "Двухфакторная аутентификация отключена.",
  // budget-ok: toast, wraps
  "Recovery codes copied.": "Коды восстановления скопированы.",
  "Disable two-factor": "Отключить второй фактор",
  "TOTP QR code": "QR-код TOTP",
  "Can't scan? Enter this key manually": "Не сканируется? Введите этот ключ вручную",
  "Code from the app": "Код из приложения",
  "*Two-factor is on.* Save these recovery codes now — each works once if you lose your authenticator. *They won't be shown again.*":
    "*Второй фактор включён.* Сохраните коды восстановления сейчас — каждый срабатывает один раз, если вы потеряете аутентификатор. *Больше они не покажутся.*",
  // budget-ok: button under a wrapping notice
  "Copy codes": "Скопировать коды",
  "Authentication code (or recovery code)": "Код подтверждения (или код восстановления)",

  "This interface is being *deleted* — the node tears it down on its next sync. It still reports the device, which is the only reason this page is showing.":
    "Этот интерфейс *удаляется* — нода снесёт его на следующей синхронизации. Она всё ещё сообщает об устройстве, только поэтому страница и открывается.",
  "*{v1} on this interface*The node couldn't read their details — they still come across when you adopt.":
    "*{v1} на этом интерфейсе*Нода не смогла прочитать их детали — при приёме они всё равно перейдут.",
  "*{v1}*Nothing is configured on this interface yet. Adopt it to add devices from the panel.":
    "*{v1}*На этом интерфейсе пока ничего не настроено. Примите его, чтобы добавлять устройства из панели.",
  "Ports recovered from its password store — its clients already dial these. The *subnet* is never written to disk, so set that below.":
    "Порты восстановлены из его хранилища паролей — клиенты уже звонят именно на них. *Подсеть* на диск не пишется, поэтому задайте её ниже.",
  // budget-ok: disclosure summary, own line
  // the collapsed routing summary. TWO sentences, one per engine arbitration — see rulesSummary().
  "Delete interface": "Удалить интерфейс",
  "Reassigning to {v1} rotates the device's keys. The current user loses access immediately and permanently — assigning them back later would still be a brand-new credential.":
    "Переназначение на {v1} перевыпускает ключи устройства. Текущий пользователь теряет доступ немедленно и безвозвратно — даже если вернуть устройство ему позже, это будут совершенно новые учётные данные.",
  "Issue a fresh link and invalidate the current one. A config already scanned keeps working until you rekey or remove the device.":
    "Выпустить новую ссылку и аннулировать текущую. Уже отсканированный конфиг продолжит работать, пока вы не смените ключи или не удалите устройство.",
  "This only turns off this user's subscription LINK — the page stops resolving. It does NOT disconnect their devices: existing connections keep working, and a config already scanned keeps working until you rekey or remove the device. To actually cut this user's access, use Block instead. Re-enabling later issues a fresh link over the same configs.":
    "Это отключает только ССЫЛКУ подписки этого пользователя — страница перестаёт открываться. Устройства при этом НЕ отключаются: существующие соединения продолжают работать, и уже отсканированный конфиг тоже, пока вы не смените ключи или не удалите устройство. Чтобы действительно закрыть доступ, используйте «Закрыть доступ». Повторное включение выпустит новую ссылку поверх тех же конфигов.",
  "Rebuilding this node's mesh link — it reconnects in a few seconds": "Пересобираем меш-линк этой ноды — она переподключится через несколько секунд",
  // budget-ok: button tooltip, no box
  "Interface defaults in Settings → Interfaces": "Значения по умолчанию для интерфейсов — в «Настройки → Интерфейсы»",
  "Open the interface (read-only) — devices, saved config, and Restore":
    "Открыть интерфейс (только чтение) — устройства, сохранённый конфиг и восстановление",
  // budget-ok: card tooltip, no box
  "Open the interface (read-only) — recreate & rekey": "Открыть интерфейс (только чтение) — пересоздать и сменить ключи",
  "Open the WDTT server (read-only) — details and Restore": "Открыть сервер WDTT (только чтение) — детали и восстановление",
  "Cancel removal — keep this node": "Отменить удаление — оставить ноду",
  "ring|Connections": "Подключения",
  "Online": "Онлайн",
  "Dots": "Точки",
  "Arrows": "Стрелки",
  "Pulse": "Пульс",
  "Flow": "Поток",
  "Off": "Выкл",
  // budget-ok: confirm sheet title, 620px wide
  "Stop sending events to *{v1}*?": "Прекратить отправку событий на *{v1}*?",
  "The previous change is still settling (*{v1}s* left).": "Предыдущее изменение ещё устаканивается (осталось *{v1} с*).",
  " The panel serves this address directly, so *the URL carries the port* (there is no separate internal port to set).":
    " Панель отдаёт этот адрес напрямую, поэтому *порт берётся из URL* (отдельного внутреннего порта задавать не нужно).",
  " As with the panel, *the URL carries the port*.": " Как и у панели, *порт берётся из URL*.",
  "*{v1} in plaintext still on the panel.* Encrypt them so the server can no longer read a client private key. Safe and resumable — the plaintext is deleted only after its encrypted copy exists.":
    "*{v1} на панели всё ещё в открытом виде.* Зашифруйте их, чтобы сервер больше не мог прочитать приватный ключ клиента. Безопасно и с возобновлением — открытая копия удаляется только после того, как появилась зашифрованная.",
  // the migration toast — two whole sentences, because only one of them mentions the purge
  // budget-ok: toast, wraps — and the phrasing matches the report line above it on purpose
  "Encrypted {v1} · purged {v2} plaintext.": "Зашифровано {v1} · вычищено {v2} в открытом виде.",
  "Encrypted {v1}.": "Зашифровано {v1}.",
  "*All stored configs are encrypted.*": "*Все сохранённые конфиги зашифрованы.*",
  "Delete *{v1}*? It's removed from *every node* it's enabled on, and its interface rules stop matching on the next sync. This can't be undone.":
    "Удалить *{v1}*? Он убирается со *всех нод*, где включён, и его правила на интерфейсах перестанут совпадать на следующей синхронизации. Отменить нельзя.",
  "Used for *unassigned* devices, and as the link the panel bakes in when you generate a config here to *test a connection yourself* before handing it out. Leave blank to emit a *{v1}* placeholder.":
    "Используется для *неназначенных* устройств и как ссылка, которую панель подставляет, когда вы генерируете конфиг здесь, чтобы *проверить соединение самому* перед выдачей. Оставьте пустым — подставится заглушка *{v1}*.",
  "This interface is gone from the node — uncheck to remove this connection from the device":
    "Этот интерфейс пропал с ноды — снимите галочку, чтобы убрать это подключение у устройства",
  "from server, or e.g. 1.1.1.1": "с сервера или, например, 1.1.1.1",
  // budget-ok: toast, wraps
  "Node force-removed.": "Нода удалена принудительно.",
  // budget-ok: icon-button tooltip, no box
  "Force remove": "Удалить принудительно",
  "Remove node": "Удалить ноду",
  // budget-ok: icon-button tooltip, no box
  "Force remove node": "Удалить ноду принудительно",
  "Flag for removal": "Пометить на удаление",
  "Removes swg-noded / swg-agent and tells the panel it's gone. Force remove is for when the server is unreachable.":
    "Удаляет swg-noded и swg-agent и сообщает панели, что ноды больше нет. Принудительное удаление — на случай, когда сервер недоступен.",
  "Via this turn-proxy": "Через этот turn-прокси",
  "The node is setting it up right now": "Нода настраивает его прямо сейчас",
  "Delete this IP record": "Удалить эту запись IP",
  "Turn-proxy removal requested — the node stops + removes it on its next sync.":
    "Удаление turn-прокси запрошено — нода остановит и удалит его на следующей синхронизации.",
  "Delete turn-proxy": "Удалить turn-прокси",
  "fields removed upstream": "поля убраны в апстриме",
  "values removed upstream": "значения убраны в апстриме",
  "Roll this client's schema to a previous app version": "Откатить схему этого клиента на предыдущую версию приложения",
  "Extra command-line flags that *pre-fill* a new {v1} server. It's self-contained — its real config lives per interface — so there's little to default here beyond advanced flags.":
    "Дополнительные флаги командной строки, которые *предзаполняют* новый сервер {v1}. Он самодостаточен — его настоящая конфигурация живёт на каждом интерфейсе — поэтому задавать здесь по умолчанию почти нечего, кроме продвинутых флагов.",
  "The ExecStart flags that *pre-fill* a new {v1} proxy. Nothing here changes proxies you've already deployed.":
    "Флаги ExecStart, которые *предзаполняют* новый прокси {v1}. Ничто здесь не меняет уже развёрнутые прокси.",
  "WDTT server removed — the node tears it down on its next sync.": "Сервер WDTT удалён — нода снесёт его на следующей синхронизации.",
  "Delete WDTT server · {v1}": "Удалить сервер WDTT · {v1}",

  "*Behind a reverse proxy.*":
    "*За обратным прокси.*",
  "*Save your encryption key now — it is shown only once.* It protects every stored client config (and your subscriptions) and is independent of your login password; store it somewhere safe (a password manager). Lose it and your login both, and you'd re-key the affected devices.":
    "*Сохраните ключ шифрования сейчас — он показывается только один раз.* Он защищает все сохранённые конфиги клиентов (и ваши подписки) и не зависит от пароля входа; держите его в надёжном месте (менеджер паролей). Потеряете и его, и пароль — придётся перевыпускать ключи затронутым устройствам.",
  "*Your encryption key.* Anyone holding this can read every stored config — treat it like a password and store it in a password manager.":
    "*Ваш ключ шифрования.* Любой, у кого он есть, может прочитать все сохранённые конфиги — относитесь к нему как к паролю и храните в менеджере паролей.",

  // ── turn-proxies: cards, setup, ExecStart, client rosters, versions, WDTT (js/turn.js) ─────────
  // Fork names, ExecStart flags, TURN_MANAGE / SWG_GH_TOKEN and bind errors stay verbatim — they are what
  // the operator greps for in logs and units.
  "Turn-proxy fork": "Форк turn-прокси",
  "Forwards to": "Ведёт на",
  "Setup new proxy": "Поднять прокси",
  "Stopped from the panel — open to Start it": "Остановлен из панели — откройте, чтобы запустить",
  "Service down on the node": "Служба не работает на ноде",
  "Forwards to a port with no managed interface behind it — likely a misconfiguration.":
    "Ведёт на порт, за которым нет управляемого интерфейса — похоже на ошибку настройки.",
  "Assigned — waiting for the node to pick it up and install it": "Назначен — ждём, пока нода подхватит и установит",
  "Turn-proxy settings in Settings → Turn proxies": "Настройки turn-прокси — в «Настройки → Turn-прокси»",
  "Turn-proxy management is *off* on this node — its configuration has it off (*turnManage*), so these are read-only here. Turn it on there and rebuild, or manage them on the box directly.":
    "Управление turn-прокси *выключено* на этой ноде — так задано в её конфигурации (*turnManage*), поэтому здесь они только для чтения. Включите там и пересоберите — или управляйте ими прямо на сервере.",
  "Turn-proxy management is *off* on this node — no Docker socket was mounted at install (*TURN_MANAGE=manual*), so these are read-only here. Add, edit or restart them on the box directly.":
    "Управление turn-прокси на этой ноде *выключено* — при установке не был примонтирован сокет Docker (*TURN_MANAGE=manual*), поэтому здесь они только для чтения. Добавляйте, правьте и перезапускайте их прямо на ноде.",

  // Collected VK IPs
  "Collected IPs": "Собранные IP",
  "Collected VK IPs": "Собранные IP VK",
  "No connections seen yet.": "Соединений пока не видели.",
  "Flush offline recorded IPs": "Очистить офлайн-записи IP",
  "Flush": "Очистить",
  "Remove {count} offline recorded for *this turn-proxy only*. Currently-online relays are kept, and other proxies are untouched.":
    "Удалить {count} из офлайн-записей *только этого turn-прокси*. Активные сейчас релеи сохранятся, другие прокси не тронуты.",
  "Flush recorded IP history": "Очистить историю записанных IP",
  "Flush the collected turn-proxy IP history across the fleet? The currently-online IPs are kept.":
    "Очистить собранную историю IP turn-прокси по всему флоту? Активные сейчас IP сохранятся.",
  "Unique VK server IPs the nodes collected via turn-proxies.": "Уникальные IP серверов VK, собранные нодами через turn-прокси.",
  "Turn IP": "IP turn",
  // budget-ok: grid header, column sizes to content
  "Last": "Последний раз",
  "Collected by": "Собрал",
  "Flush turn-proxies history": "Очистить историю turn-прокси",
  "No turn-proxy connections collected yet.": "Соединений turn-прокси пока не собрано.",

  // Service lifecycle
  "Turn-proxy {verb} requested — applies on the node's next sync.":
    "Запрошено: {verb} turn-прокси — применится на следующей синхронизации ноды.",
  "Turn-proxy update requested — applies on the node's next sync.":
    "Обновление turn-прокси запрошено — применится на следующей синхронизации ноды.",
  "Pending turn-proxy request cancelled.": "Ожидающий запрос turn-прокси отменён.",
  // budget-ok: toast, wraps
  "Restart requested — applies on the node's next sync.": "Перезапуск запрошен — применится на следующей синхронизации ноды.",
  // budget-ok: toast, wraps
  "Stop requested — applies on the node's next sync.": "Остановка запрошена — применится на следующей синхронизации ноды.",
  // budget-ok: toast, wraps
  "Start requested — applies on the node's next sync.": "Запуск запрошен — применится на следующей синхронизации ноды.",
  "Turn-proxy adopt requested — the node reads it on its next sync.":
    "Приём turn-прокси запрошен — нода прочитает его на следующей синхронизации.",
  "Turn-proxy install requested — the node downloads + starts it on its next sync.":
    "Установка turn-прокси запрошена — нода скачает и запустит его на следующей синхронизации.",
  "No changes.": "Изменений нет.",
  // budget-ok: toast, wraps
  "Title saved — the proxy keeps running.": "Название сохранено — прокси продолжает работать.",
  // budget-ok: toast, wraps
  "Title saved.": "Название сохранено.",
  "Start the service on the node": "Запустить службу на ноде",
  "Stop the service on the node (stays down until started)": "Остановить службу на ноде (останется остановленной до запуска)",
  "Restart the service on the node": "Перезапустить службу на ноде",
  "Re-download the binary and start the service on the node": "Перекачать бинарник и запустить службу на ноде",
  "Installing…": "Устанавливаю…",
  "Reinstall": "Переустановить",

  // ExecStart editor
  "Changing any field rewrites the unit's ExecStart on the node and restarts it.":
    "Изменение любого поля перезаписывает ExecStart юнита на ноде и перезапускает его.",
  "The parameters below are placed verbatim after `-connect` — wrap key, wrap mode, any flags the fork supports.":
    "Параметры ниже подставляются дословно после `-connect` — ключ обёртки, режим обёртки, любые флаги, которые поддерживает форк.",
  // budget-ok: field <label>, own line
  "Listen IP": "IP для подключений",
  "Port {v1} is open without encryption": "Порт {v1} открыт без шифрования",
  "The panel accepts connections on it from any address, past your proxy. The proxy is on this same server, so the port can be closed to the outside: everything else keeps working as before.":
    "Панель принимает на нём подключения с любых адресов, минуя ваш прокси. Прокси стоит на этом же сервере, поэтому порт можно закрыть снаружи: всё остальное будет работать как раньше.",
  "Go to the setting": "Перейти к настройке",
  "Don't show again": "Больше не показывать",
  "127.0.0.1 is already filled in: save, and the port answers only your proxy on this server.": "127.0.0.1 уже вписан: сохраните, и порт будет отвечать только вашему прокси на этом сервере.",
  "Forward to": "Куда перенаправлять",
  "no obfuscation": "без обфускации",
  "(latest)": "(последняя)",
  "Custom IP:Port…": "Свой IP:порт…",
  "Server parameters": "Параметры сервера",
  "Obfuscation": "Обфускация",
  // budget-ok: inline button beside a wide input
  "Generate key": "Сгенерировать ключ",
  // budget-ok: link-button beside a wide input
  "Generate": "Сгенерировать",
  "Not generated yet": "Ещё не сгенерирован",
  "ExecStart parameters": "Параметры ExecStart",
  // budget-ok: textarea placeholder, wide field
  "extra flags — appended verbatim, e.g. -debug": "дополнительные флаги — подставляются дословно, например -debug",
  "64 hex chars — blank = a fresh key per proxy": "64 hex-символа — пусто = свежий ключ на каждый прокси",
  "Bridge node: the proxy binds `0.0.0.0` inside the container and this port is published, so enter the node's *public* IP/host (what clients dial) here.":
    "Нода на bridge: прокси слушает `0.0.0.0` внутри контейнера, а порт публикуется, поэтому укажите здесь *публичный* IP или хост ноды (куда звонят клиенты).",
  "This forwards to a port with no managed interface behind it. Make sure a wg/awg interface is really listening there, or clients reach the proxy but get no tunnel.":
    "Он ведёт на порт, за которым нет управляемого интерфейса. Убедитесь, что там действительно слушает интерфейс wg/awg, иначе клиенты дойдут до прокси, но туннеля не получат.",
  "This *stops, disables and removes* the turn-proxy service *{label}* on the node. Clients pointed at it stop connecting. This can't be undone. (To keep the service running and only unlink it from the panel, use *Disconnect*.)":
    "Это *останавливает, отключает и удаляет* службу turn-прокси *{label}* на ноде. Клиенты, направленные на неё, перестанут подключаться. Отменить нельзя. (Чтобы служба продолжила работать и только отвязалась от панели, используйте *Отвязать*.)",
  "WDTT servers are *self-contained* — each owns its own WireGuard interface. The interface name, subnet, endpoint / DTLS port, internal WG port, egress, routing and filters are set *per interface* (in the interface's create / edit modal), and the WRAP password is minted on the node — everything on the top line is a placeholder. Only the extra flags below pre-fill a new WDTT instance.":
    "Серверы WDTT *самодостаточны* — у каждого свой интерфейс WireGuard. Имя интерфейса, подсеть, эндпоинт и порт DTLS, внутренний порт WG, выход, маршрутизация и фильтры задаются *для каждого интерфейса* (в окне создания или правки интерфейса), а пароль WRAP выпускается на ноде — всё в верхней строке лишь заглушки. Только дополнительные флаги ниже предзаполнят новый экземпляр WDTT.",
  "You're setting the *default* parameters for the actual turn-proxies you'll create on nodes later — nothing is deployed now. The top line is filled in per real proxy: the node's *listen* address (`server_ip:port`), the *interface* it forwards to (`interface_ip:port`), and the obfuscation you set above — those are placeholders here. Whatever you type below is appended to the command as-is.":
    "Вы задаёте параметры *по умолчанию* для тех turn-прокси, которые создадите на нодах позже — сейчас ничего не разворачивается. Верхняя строка подставляется для каждого реального прокси: *внешний адрес* ноды (`server_ip:port`), *интерфейс*, на который он ведёт (`interface_ip:port`), и заданная выше обфускация — здесь это заглушки. Всё, что вы наберёте ниже, добавится к команде как есть.",
  "The top line is this proxy's actual command — the *listen* address and *interface* you set above, plus the obfuscation here. Whatever you type below is appended verbatim.":
    "Верхняя строка — настоящая команда этого прокси: заданные выше *внешний адрес* и *интерфейс* плюс обфускация берётся из панели. Всё, что вы наберёте ниже, добавится к строке запуска.",

  // Client app picker
  // budget-ok: picker heading, own line
  "Select an app for each OS": "Выберите приложение для каждой ОС",
  "not offered": "не предлагается",
  "no client": "нет клиента",
  "Not offered": "Не предлагается",
  // budget-ok: hover bubble, wraps
  " — {os} users get no card for this server": " — пользователи {os} не увидят карточку этого сервера",
  "Don't offer": "Не предлагать",
  " for {os}": " для {os}",
  // budget-ok: faint hint under a picker option, wraps
  "no card on their page": "карточки на их странице не будет",
  // budget-ok: hint block, wraps
  "Pick a client app above first.": "Сначала выберите клиентское приложение выше.",

  // Client rosters (schema diffs)
  "Client rosters": "Реестры клиентов",
  "Each client app's config schema vs upstream on GitHub.": "Схема конфигурации каждого клиента против апстрима на GitHub.",
  "new adoptable fields ·": "новых полей к принятию ·",
  "new values ·": "новых значений ·",
  // budget-ok: inside wrapping hint prose
  "new items that need a panel update (encoder wiring) before they work.":
    "новых пунктов, которым нужно обновление панели (поддержка в кодировщике), чтобы заработать.",
  "Set version": "Задать версию",
  "rolls a client back to a previous app version.": "откатывает клиент на предыдущую версию приложения.",
  "Review": "Разобрать",
  // budget-ok: sheet title, 740px wide
  "Review changes": "Разобрать изменения",
  "Rate-limited by GitHub (60/hour unauthenticated); set `SWG_GH_TOKEN` to lift it. A field tagged \"needs wiring\" becomes usable after a panel update.":
    "GitHub ограничивает частоту (60/час без авторизации); задайте `SWG_GH_TOKEN`, чтобы снять лимит. Поле с пометкой «нужна поддержка» станет доступным после обновления панели.",
  "new adoptable fields": "новые поля к принятию",
  "new values for existing settings": "новые значения существующих настроек",
  "new fields/values — need a panel update to use": "новые поля и значения — нужны обновления панели",
  // budget-ok: <select> option, sizes to content
  "↻ Track latest": "↻ Следить за последней",
  // budget-ok: link text in a version cell, wraps
  "couldn't fetch": "не удалось получить",
  "Preserve current": "Оставить как есть",
  "adopting…": "принимаю…",
  "Adopt changes": "Принять изменения",
  "Schema changes for": "Изменения схемы для",
  " (upstream {ver})": " (апстрим {ver})",
  "Needs-wiring": "Нужна поддержка",
  "items can't be adopted until a panel update teaches the encoder to emit them.":
    "нельзя принять, пока обновление панели не научит кодировщик их выдавать.",
  "Check all": "Отметить все",
  "Add {value} to {field}": "Добавить {value} в {field}",
  "Remove {value} from {field}": "Убрать {value} из {field}",
  "Needs wiring": "Нужна поддержка",
  "Upstream changes to": "Изменения в апстриме у",
  "'s config schema since you last reviewed it. Adopting records you've caught up — the schema edit itself, if one's needed, is a code change.":
    " с момента, когда вы разбирали её в прошлый раз. Принятие фиксирует, что вы в курсе — сама правка схемы, если она нужна, делается в коде.",
  "The source moved but nothing field-level was parsed — adopt to acknowledge the new commit.":
    "Исходник сдвинулся, но на уровне полей ничего не разобрано — примите, чтобы отметить новый коммит.",
  "source changed": "исходник изменился",
  "Best-effort parse (Python/Go source)": "Разбор по мере сил (исходник Python/Go)",

  // Versions
  "Installed": "Установлено",
  // budget-ok: <select> option, sizes to content
  "Use latest version": "Использовать последнюю версию",
  "Held: updates skip this version until the fork's settings (the gear) say Use latest version.": "Держим эту версию: обновления её пропускают, пока в настройках форка (шестерёнка) не выбрано «Использовать последнюю версию».",
  "Version & rollback": "Версия и откат",
  "Pinned to *{held}* but the node is still running *{inst}* — the version swap failed on the node (often a checksum mismatch). Check the proxy's status, then re-try or pick a different version.":
    "Закреплена *{held}*, но нода всё ещё работает на *{inst}* — смена версии на ноде не удалась (часто из-за несовпадения контрольной суммы). Проверьте состояние прокси, затем повторите или выберите другую версию.",
  "{fork} servers share one binary per node, so the version is per node — every {fork} instance on a node moves together. Choosing a version *holds* it there: updates skip it. *Use latest* takes each new release when you update — from the update badge at the top, or on the schedule in Settings → Turn proxies when it is on.":
    "Серверы {fork} используют один бинарник на ноду, поэтому версия задаётся на ноду — все экземпляры {fork} на ноде переезжают вместе. Выбранная версия *удерживается*: обновления её пропускают. *Использовать последнюю* берёт каждый новый релиз при обновлении — из значка обновлений вверху или по расписанию в «Настройки → Turn-прокси», если оно включено.",
  "{fork} servers share one binary per node, so the version is per node — every {fork} instance on a node moves together. Choosing a version *holds* it there: updates skip it. *Use latest* follows the panel's own build: it moves when the panel updates.":
    "Серверы {fork} используют один бинарник на ноду, поэтому версия задаётся на ноду — все экземпляры {fork} на ноде переезжают вместе. Выбранная версия *удерживается*: обновления её пропускают. *Использовать последнюю* следует за сборкой самой панели: версия меняется, когда обновляется панель.",

  // Setup sheet
  "Source": "Источник",
  "Install a fork": "Установить форк",
  "Adopt existing service": "Принять существующую службу",
  "Adopt a turn-proxy already running as a systemd service on this node.":
    "Принять turn-прокси, который уже работает как служба systemd на этой ноде.",
  "The node reads the unit's ExecStart (listen, forwards-to, wrap key) on its next sync and it shows up here.":
    "Нода прочитает ExecStart юнита (прослушивание, куда ведёт, ключ обёртки) на следующей синхронизации, и он появится здесь.",
  "Service unit path": "Путь к юниту службы",
  "What clients dial (over the VK relay)": "Куда звонят клиенты (через реле VK)",
  "Clients dial `{v1}` now": "Сейчас клиенты подключаются к `{v1}`",
  "When the node's address changes, the server and the subscription page follow. A link already added to an app has to be added again.":
    "Сменится адрес ноды — сервер и страница подписки перейдут на новый сами. Ссылку, уже добавленную в приложение, нужно будет добавить заново.",
  "This node's address is fixed in its settings, so a new public IP is not picked up by itself. Choose Auto (public IP) in {v1}, and the server and the subscription page will follow it. A link already added to an app has to be added again.":
    "Адрес этой ноды закреплён в её настройках, поэтому новый внешний IP сам не подхватится. Выберите «Авто (внешний IP)» в разделе {v1} — сервер и страница подписки будут следовать за ним. Ссылку, уже добавленную в приложение, нужно будет добавить заново.",
  "This node has no address yet — set its ingress address in {v1}, or enter a host here.": "У этой ноды пока нет адреса — задайте адрес входа в разделе {v1} или введите хост здесь.",
  "This node has no address yet — enter a host.": "У этой ноды пока нет адреса — введите хост.",
  "Listens on all addresses (0.0.0.0); clients dial `{v1}`.": "Слушает на всех адресах (0.0.0.0); клиенты подключаются к `{v1}`.",
  "Listens on all addresses (0.0.0.0), and clients have no host to dial — set the node's ingress address in {v1}.":
    "Слушает на всех адресах (0.0.0.0), а клиентам некуда подключаться — задайте адрес входа ноды в {v1}.",
  "Not an address of this node, so it listens on all addresses (0.0.0.0).": "Это не адрес этой ноды, поэтому сервер слушает на всех адресах (0.0.0.0).",

  // WDTT server
  "WDTT server requested — the node installs it on its next sync. Add its devices on the Devices tab.":
    "Сервер WDTT запрошен — нода установит его на следующей синхронизации. Устройства для него добавляйте на вкладке «Устройства».",
  // budget-ok: field <label>, own line
  "Serves": "Обслуживает",
  "Built-in userspace WireGuard": "Встроенный WireGuard в userspace",
  "WDTT owns its own WireGuard interface — devices attach to it directly (no forwards-to). WDTT mints each device's key + IP on connect; you add + manage its devices on the Devices tab.":
    "У WDTT собственный интерфейс WireGuard — устройства подключаются прямо к нему (никуда вести не нужно). WDTT выпускает ключ и IP каждого устройства при подключении; добавлять и вести устройства — на вкладке «Устройства».",
  // budget-ok: disclosure title, own line
  "Advanced — built-in interface": "Дополнительно — встроенный интерфейс",
  "Internal subnet": "Внутренняя подсеть",
  "Auto-assigned to avoid collisions with this node's other WDTT servers, interfaces, and ports.":
    "Назначается автоматически, чтобы не столкнуться с другими серверами WDTT, интерфейсами и портами этой ноды.",
  "Restoring the vaulted server identity": "Возвращаем идентичность сервера из хранилища",
  "A vaulted identity exists — restore it to bring this server back with its original key":
    "Идентичность есть в хранилище — восстановите её, чтобы вернуть сервер с исходным ключом",
  "Installing / starting on the node": "Устанавливаем / запускаем на ноде",
  "Connected to this WDTT server": "Подключены к этому серверу WDTT",
  "WDTT fork": "Форк WDTT",
  "Fork, endpoint and listen port are edited from the WDTT-proxy modal.":
    "Форк, эндпоинт и порт прослушивания правятся в окне WDTT-прокси.",
  "Change the endpoint or port?": "Изменить эндпоинт или порт?",
  "Change the internal WG port?": "Изменить внутренний порт WG?",
  "Apply change": "Применить",
  "Change {what}?": "Изменить {what}?",
  "saving…": "сохраняю…",
  "Changing the endpoint or port rewrites the unit's ExecStart on the node and restarts it — every device's link is re-issued.":
    "Смена эндпоинта или порта перезаписывает ExecStart юнита на ноде и перезапускает его — ссылки всех устройств перевыпускаются.",
  "— self-contained (its own userspace-WireGuard)": "— самодостаточен (свой WireGuard в userspace)",
  "Egress, routing & filters": "Выход, маршрутизация и фильтры",
  "Edit interface": "Изменить интерфейс",
  "This server was wiped. Its identity (server keypair + owner password) is *escrowed in your Encryption Vault*. *Restore* to bring it back with its original identity — no user re-imports.":
    "Этот сервер был стёрт. Его идентичность (пара ключей сервера и пароль владельца) *депонирована в вашем хранилище шифрования*. *Восстановить* — вернуть его с исходной идентичностью, повторный импорт пользователям не нужен.",
  "No escrowed identity is stored for this server.": "Для этого сервера депонированной идентичности нет.",
  "Restoring the original server identity — the node applies it on its next sync.":
    "Возвращаем исходную идентичность сервера — нода применит её на следующей синхронизации.",
  "Recreate with a fresh identity?": "Пересоздать с новой идентичностью?",
  "This *abandons the vaulted server identity* and generates a NEW server key for *{iface}*. Every existing user must *re-import* their link. Use this only if the Encryption Vault can't be unlocked. Type *{iface}* to confirm.":
    "Это *отказывается от депонированной идентичности сервера* и выпускает НОВЫЙ ключ сервера для *{iface}*. Всем существующим пользователям придётся *импортировать заново* свою ссылку. Делайте это, только если хранилище шифрования не открывается. Введите *{iface}* для подтверждения.",
  "This stops and removes the WDTT server *{iface}* on this node and disconnects its devices. Each device's credential is a password on *this* server, so the devices go with it (a device that also has connections elsewhere keeps them). Type *{iface}* to confirm.":
    "Это останавливает и удаляет сервер WDTT *{iface}* на этой ноде и отключает его устройства. Учётные данные каждого устройства — это пароль на *этом* сервере, поэтому устройства уходят вместе с ним (устройство, у которого есть подключения ещё где-то, их сохраняет). Введите *{iface}* для подтверждения.",
  "This server is being *taken over* right now — its settings are read-only until the node reports the result.":
    "Этот сервер *принимается* прямо сейчас — его настройки только для чтения, пока нода не сообщит результат.",
  "*WDTT* owns its own *WireGuard* interface *({iface} · {addr})* and mints each device's key on connect.":
    "*WDTT* владеет собственным интерфейсом *WireGuard* *({iface} · {addr})* и выпускает ключ каждого устройства при подключении.",

  // ── interfaces: adopt, details, create/edit, key drift, mesh links (js/iface.js) ────────────────
  // "Adopt" is the panel's word for taking over an interface the node already runs — «принять», kept
  // consistent with the button. WireGuard / AmneziaWG / WDTT / DTLS stay untranslated.
  "Ignored interfaces": "Скрытые интерфейсы",
  "Interfaces found on your nodes that you told the panel to leave alone. They keep running exactly as they are — nothing here is managed, and nothing is shown on the node's page. *Adopt* one to start managing it.":
    "Интерфейсы, найденные на ваших нодах, которые вы велели панели не трогать. Они продолжают работать как есть — здесь ничем не управляют и на странице ноды ничего не показывают. *Примите* один, чтобы начать им управлять.",
  "This interface is *ignored* — the panel isn't managing it and it's hidden from the node's page. It's listed in *Settings → Interfaces*. *Un-ignore* to bring it back as a candidate, or *Adopt* to start managing it now.":
    "Этот интерфейс *скрыт* — панель им не управляет и не показывает его на странице ноды. Он перечислен в *Настройки → Интерфейсы*. *Вернуть* — чтобы снова считать его кандидатом, или *Принять* — чтобы начать управлять прямо сейчас.",
  "A WDTT server is *installed here but not running*. It owns its own tunnel device, so while it is stopped there is no interface, no socket and no process — this directory is its only trace. *Adopt* takes it over and starts it, keeping its server key and devices, so existing clients keep working; *Ignore* leaves it alone.":
    "Здесь *установлен, но не запущен* сервер WDTT. Он владеет собственным туннельным устройством, поэтому пока он остановлен, нет ни интерфейса, ни сокета, ни процесса — этот каталог его единственный след. *Принять* берёт его под управление и запускает, сохраняя ключ сервера и устройства, так что существующие клиенты продолжат работать; *Скрыть* оставит его в покое.",
  "*Its ports couldn't be identified*, so adoption will offer defaults — replace them with the ports this server was actually listening on. Clients dial the port written into the config they already hold, so adopting on the wrong one leaves every existing device unable to connect until you re-issue and re-distribute the links.":
    "*Порты определить не удалось*, поэтому при приёме предложат значения по умолчанию — замените их портами, которые сервер действительно слушал. Клиенты звонят на порт, записанный в уже выданном им конфиге, поэтому приём на неверном порту оставит все существующие устройства без связи, пока вы не перевыпустите и не раздадите их ссылки.",
  "This is a *WDTT* interface — a userspace tunnel owned by its own server. *Adopt* takes it over keeping its identity and passwords, so existing clients keep working; *Ignore* leaves it alone.":
    "Это интерфейс *WDTT* — туннель в userspace, которым владеет собственный сервер. *Принять* берёт его под управление, сохраняя идентичность и пароли, так что существующие клиенты продолжат работать; *Скрыть* оставит его в покое.",
  "This interface is on the node but the panel doesn't manage it, so its type isn't established yet — *you choose it while adopting*. *Adopt* to start managing it (its existing devices are kept), or *Ignore* to dismiss it.":
    "Этот интерфейс есть на ноде, но панель им не управляет, поэтому его тип ещё не определён — *вы выбираете его при приёме*. *Принять* — начать управлять (существующие устройства сохранятся), *Скрыть* — убрать из предложений.",
  "Un-ignore": "Вернуть",
  "Ignore": "Скрыть",
  "Interface details": "Об интерфейсе",
  "Interface details (saved)": "Об интерфейсе (сохранённое)",
  "Interface (lost — no recoverable key)": "Интерфейс (потерян — ключ не восстановить)",
  "Start managing this interface from the panel": "Начать управлять этим интерфейсом из панели",
  "Installed on disk, nothing running": "Установлен на диске, ничего не запущено",
  "not running": "не запущен",
  "Type": "Тип",
  "chosen when you adopt": "выбирается при приёме",
  // budget-ok: card row label, own cell
  "Server identity": "Идентичность сервера",
  "Server address": "Адрес сервера",
  "Server name": "Имя сервера",
  // budget-ok: Panel heading, own line
  "Devices on this server": "Устройства этого сервера",
  "Devices on this interface": "Устройства на этом интерфейсе",
  "LAST SEEN": "БЫЛ",
  "EXPIRES": "ИСТЕКАЕТ",
  "TRANSFER": "ТРАФИК",
  "PUBLIC KEY": "ПУБЛИЧНЫЙ КЛЮЧ",
  "LAST HANDSHAKE": "ПОСЛЕДНИЙ ХЕНДШЕЙК",
  "connected before": "подключался раньше",
  "never connected": "не подключался",
  "Password store": "Хранилище паролей",
  "none found": "не найдено",
  "Adopting — the node starts this server with its existing key on the next sync.":
    "Принимаем — нода запустит этот сервер с его существующим ключом на следующей синхронизации.",
  "Adopting the WDTT server — the node takes it over on its next sync.":
    "Принимаем сервер WDTT — нода возьмёт его под управление на следующей синхронизации.",
  "Adopting interface — the node will start managing it.": "Принимаем интерфейс — нода начнёт им управлять.",
  "Its *server key and passwords are kept* — the panel installs our build over this config directory and starts it, so any client that already has a config keeps working.":
    "Его *ключ сервера и пароли сохраняются* — панель ставит нашу сборку поверх этого каталога конфигурации и запускает её, поэтому любой клиент с уже выданным конфигом продолжает работать.",
  "Its *server key and passwords are kept* — a panel-managed instance is built that reuses them, then the old process is stopped. Every client that already has a config keeps working.":
    "Его *ключ сервера и пароли сохраняются* — собирается управляемый панелью экземпляр, который их переиспользует, после чего старый процесс останавливается. Каждый клиент с уже выданным конфигом продолжает работать.",
  "Its *server key and existing devices are kept* (add-only — the panel never removes devices it didn't create), so nothing needs re-distributing.":
    "Его *ключ сервера и существующие устройства сохраняются* (только добавление — панель никогда не удаляет устройства, которых не создавала), поэтому ничего раздавать заново не нужно.",
  "This interface has {count} existing. Changing the *listen port* or *endpoint* will break their current configs — you'd re-distribute the QR codes.":
    "На этом интерфейсе уже есть {count}. Смена *порта прослушивания* или *эндпоинта* сломает их текущие конфиги — QR придётся раздать заново.",
  "A *WDTT server owns this interface* and manages its own devices. Adopting it as {type} leaves both the panel and that server writing the same device list — it appears to work until they disagree. Adopt it as *WDTT* unless you know why you want this.":
    "Этим интерфейсом *владеет сервер WDTT*, и он сам управляет своими устройствами. Приём его как {type} оставит и панель, и этот сервер писать один и тот же список устройств — всё выглядит рабочим, пока они не разойдутся. Принимайте его как *WDTT*, если не знаете точно, зачем вам иначе.",
  "Start managing this interface on {node}. The panel doesn't know its type — {choose}":
    "Начать управлять этим интерфейсом на {node}. Панель не знает его тип — {choose}",
  "choose it below": "выберите его ниже",
  // budget-ok: continues the intro sentence, wraps
  ". Preselected {type} because {why}": ". Предварительно выбран {type}, потому что {why}",
  "Interface type": "Тип интерфейса",
  "Server fork": "Форк сервера",
  "Interface name": "Имя интерфейса",
  "Endpoint host / IP": "Хост / IP эндпоинта",
  "Public endpoint host / IP": "Публичный хост / IP эндпоинта",
  "Auto (node's detected address)": "Авто (определённый адрес ноды)",
  "IP or hostname — e.g. vpn.example.com": "IP или имя хоста — например, vpn.example.com",
  "vpn.xyz.com or 203.0.113.7": "vpn.xyz.com или 203.0.113.7",
  "What clients dial": "Куда звонят клиенты",
  "What clients dial. Leave blank to use the node's detected address.":
    "Куда звонят клиенты. Оставьте пустым, чтобы использовать определённый адрес ноды.",
  "What clients dial — config-facing only": "Куда звонят клиенты — только для конфигов",
  "Tunnel subnet (CIDR)": "Подсеть туннеля (CIDR)",
  "Tunnel subnet": "Подсеть туннеля",
  // budget-ok: field <label>, own line
  "Listen port (DTLS)": "Внешний порт (DTLS)",
  // budget-ok: field <label> / card row label, own line
  "Listen port": "Внешний порт",
  "Internal WG port": "Внутренний порт WG",
  // budget-ok: field hint, wraps
  "The server's own tunnel port": "Собственный туннельный порт сервера",
  "The server's own tunnel port — not dialled by clients": "Собственный туннельный порт сервера — клиенты на него не звонят",
  "DTLS listen (outside)": "Приём DTLS (снаружи)",
  "Loopback userspace-WG port (server-internal)": "Локальный порт userspace-WG (внутри сервера)",
  "Which WDTT server implements this instance": "Какой сервер WDTT реализует этот экземпляр",
  "Datapath": "Путь данных",
  "The traffic on this leg comes from *{peer}*, so its datapath is chosen there — open this link from {peer}'s page.":
    "Трафик на этом плече идёт со стороны *{peer}*, поэтому путь данных выбирается там — откройте эту связь со страницы {peer}.",
  // Reachable when smart rules name this peer but the panel has not planned a leg for them — usually
  // because no node sync has landed since the panel started. The sentence it replaced claimed only a
  // whole-interface cascade can be accelerated, which stopped being true when smart legs became relayable.
  "The panel hasn't worked out this link's routes yet, so there is nothing to accelerate here. The choice appears after *{node}*'s next sync.":
    "Панель ещё не рассчитала маршруты этой связи, так что ускорять здесь пока нечего. Выбор появится после следующей синхронизации *{node}*.",
  // Under a whole-interface cascade "accelerated" reads as "this interface"; under a smart one it does not.
  "Only the destinations *{ifaces}* routes over this link are relayed — the rest of that traffic is untouched. And the relay terminates TCP, so UDP keeps forwarding either way.":
    "В релей уходят только те назначения, которые *{ifaces}* маршрутизирует через эту связь, — остальной трафик не затрагивается. И релей терминирует TCP, поэтому UDP в любом случае остаётся на пересылке.",
  "Nothing sends its whole traffic through this link yet. Set an interface's egress to *Forward to {peer}* and the datapath choice appears here.":
    "Пока ни один интерфейс не отправляет через эту связь весь свой трафик. Задайте в выходе интерфейса *Переслать на {peer}* — и выбор пути данных появится здесь.",
  "Existing devices": "Существующие устройства",
  // budget-ok: card row label, own cell
  "Config file": "Файл конфигурации",
  "Config directory": "Каталог конфигурации",
  // budget-ok: field <label>, own line
  "Config path": "Путь к конфигурации",
  "Protocol": "Протокол",
  "recoverable": "восстановим",
  "not found": "не найдено",
  "Not found": "Не найдено",
  "Path to the server's key file": "Путь к файлу ключа сервера",
  "If you know where it lives, point at it — the node checks the file first and adopts only if it can read it. Nothing is stopped or overwritten until that check passes, so a wrong path costs nothing.":
    "Если знаете, где он лежит, укажите — нода сперва проверит файл и примет сервер, только если сможет его прочитать. Пока проверка не пройдена, ничего не останавливается и не перезаписывается, так что неверный путь ничего не стоит.",
  "The directory holding its": "Каталог, где лежит его",
  "— for an install the node hasn't discovered (moved, renamed, or stopped).":
    "— для установки, которую нода не обнаружила (перенесена, переименована или остановлена).",
  "the node no longer reports a WDTT install at this path — it may have been started (look for it as an interface) or removed.":
    "нода больше не сообщает об установке WDTT по этому пути — возможно, её запустили (ищите как интерфейс) или удалили.",
  "This node runs in a container, so it can only read paths inside it — a config elsewhere on the host is invisible from here. *The interface must be running*: the node then adopts it from the live interface (keys, devices, ports and AmneziaWG parameters, all fresher than any file). A stopped interface whose config the node can't read cannot be adopted.":
    "Эта нода работает в контейнере, поэтому видит только пути внутри него — конфиг где-то ещё на хосте отсюда не виден. *Интерфейс должен быть запущен*: тогда нода примет его прямо с работающего интерфейса (ключи, устройства, порты и параметры AmneziaWG — всё свежее любого файла). Остановленный интерфейс, чей конфиг нода прочитать не может, принять нельзя.",
  // budget-ok: toolbar button, row has a grow spacer
  "Adopt existing": "Принять существующий",
  "Taking over an interface already on the node — its keys and devices are kept.":
    "Берём под управление интерфейс, который уже есть на ноде — его ключи и устройства сохраняются.",
  "If the node has discovered this server it is quicker to adopt it from its *orphan card* on the node screen — the node has already read its fork, ports and identity. Point at the directory here when it hasn't: an install that was moved, renamed, or is stopped.":
    "Если нода уже обнаружила этот интерфейс, лучше принять его с *карточки* на странице ноды — нода уже прочитала его форк, порты и идентичность. Используйте этот функционал только если нода не смогла обнаружить самостоятельно: установка перенесена, переименована или остановлена.",
  // budget-ok: field hint, wraps
  "Fixed — must match the devices that reference it.": "Фиксировано — должно совпадать с устройствами, которые на него ссылаются.",
  "Subnet already used by {iface} on {node} — interface subnets must be unique across the fleet.":
    "Подсеть уже занята интерфейсом {iface} на {node} — подсети интерфейсов должны быть уникальны по всему флоту.",
  "AmneziaWG parameters": "Параметры AmneziaWG",
  "Rendered into configs/QRs. Leave blank to keep the interface's existing values.":
    "Подставляются в конфиги и QR. Оставьте пустым, чтобы сохранить текущие значения интерфейса.",
  "Pushed to the node's interface and rendered into configs/QRs. Existing devices must re-import after a change, except a change of disguise: each side sends its own.":
    "Отправляются на интерфейс ноды и подставляются в конфиги и QR. После изменения существующим устройствам нужен повторный импорт — кроме смены маскировки: каждая сторона отправляет свою.",
  // AmneziaWG "Disguise as" — the picker over I1–I5 in the Edit sheet (docs/AWG-MIMICRY-PLAN.md §3.1, §5)
  "Disguise as": "Маскировка под",
  "mimic|Off": "Нет",
  "DNS query": "DNS-запрос",
  "Built-in": "Встроенная",
  "mimic|Custom": "Своя",
  "disguise: off": "маскировка: нет",
  "disguise: QUIC": "маскировка: QUIC",
  "disguise: DNS": "маскировка: DNS",
  "disguise: built-in": "маскировка: встроенная",
  "disguise: custom": "маскировка: своя",
  "no packets before the handshake": "без пакетов перед хендшейком",
  "1 packet, {v1}–{v2} bytes": "1 пакет, {v1}–{v2} байт",
  "The disguise sends before each handshake: {v1}, {v2} — about {v3} a month for a device that stays connected.":
    "Маскировка отправляет перед каждым хендшейком: {v1}, {v2} — около {v3} в месяц для постоянно подключённого устройства.",
  "No packets before the handshake.": "Перед хендшейком пакетов нет.",
  "{v1} is {v2} — above 1232 it may be split on a 1280-byte path, and split packets stand out.":
    "{v1} — {v2}. Больше 1232 пакет может быть фрагментирован на пути с MTU 1280, а фрагменты заметны.",
  "The set every swgPanel install ships, the same on every server.": "Набор, который ставит каждая установка swgPanel, — одинаковый на всех серверах.",
  "QUIC looks most natural on UDP 443 — this interface listens on {v1}.": "QUIC естественнее всего выглядит на UDP 443, а этот интерфейс слушает {v1}.",
  "Changes only what the packets before each handshake look like. It does not help where only listed addresses are allowed — a TURN server is the way there.":
    "Меняет только вид пакетов перед каждым хендшейком. Не помогает там, где разрешены только адреса из списка, — там нужен TURN-сервер.",
  "Configs issued from now on carry no disguise.": "Новые конфиги будут без маскировки.",
  "Configs issued from now on are disguised as {v1}.": "Новые конфиги будут маскироваться под {v1}.",
  "Configs issued from now on carry the I1–I5 below.": "Новые конфиги получат I1–I5, заданные ниже.",
  // budget-ok: a hint line under the picker, wraps
  "On Save, devices keep working. Configs issued or re-imported from now on carry no disguise. Devices on this interface keep their current one until re-imported ({v1}).":
    "После сохранения устройства продолжат работать. Конфиги, выданные или переимпортированные с этого момента, будут без маскировки. Устройства на этом интерфейсе сохранят прежнюю до переимпорта ({v1}).",
  // budget-ok: a hint line under the picker, wraps
  "On Save, devices keep working. Configs issued or re-imported from now on are disguised as {v1}. Devices on this interface keep their current disguise until re-imported ({v2}).":
    "После сохранения устройства продолжат работать. Конфиги, выданные или переимпортированные с этого момента, будут маскироваться под {v1}. Устройства на этом интерфейсе сохранят прежнюю маскировку до переимпорта ({v2}).",
  // budget-ok: a hint line under the picker, wraps
  "On Save, devices keep working. Configs issued or re-imported from now on carry the I1–I5 below. Devices on this interface keep their current ones until re-imported ({v1}).":
    "После сохранения устройства продолжат работать. Конфиги, выданные или переимпортированные с этого момента, получат I1–I5, заданные ниже. Устройства на этом интерфейсе сохранят прежние до переимпорта ({v1}).",
  "The interface restarts; connected devices reconnect in about 15 seconds.": "Интерфейс перезапустится; подключённые устройства переподключатся примерно через 15 секунд.",
  "{v1}: a random part is at most 1000 bytes — split it, like <r 1000><r 214>.": "{v1}: случайная часть — не больше 1000 байт; разбейте её, например <r 1000><r 214>.",
  "{v1}: <c> is gone from AmneziaWG 3.x, and apps refuse the whole config.": "{v1}: тега <c> нет в AmneziaWG 3.x — приложения отвергнут весь конфиг.",
  "{v1}: <t> appears twice — once per packet at most.": "{v1}: <t> встречается дважды — в пакете он может быть только один.",
  "{v1}: holds a character apps cannot read — a line break, a tab, or anything outside plain ASCII.": "{v1}: содержит символ, который приложения не прочитают, — перевод строки, табуляцию или что-либо кроме обычного ASCII.",
  "{v1}: more than one UDP packet can carry (65,507 bytes).": "{v1}: больше, чем вмещает один UDP-пакет (65 507 байт).",
  "{v1}: longer than 4096 characters.": "{v1}: длиннее 4096 символов.",
  "{v1}: apps cannot read {v2} — use <b 0x…>, <r N>, <rc N>, <rd N> or <t>.": "{v1}: приложения не прочитают {v2} — используйте <b 0x…>, <r N>, <rc N>, <rd N> или <t>.",
  // budget-ok: disclosure title, own line
  "Filters & abuse": "Фильтры и ограничения",
  "Advanced settings": "Дополнительно",
  "MTU · keepalive · DNS": "MTU · keepalive · DNS",
  "Blank = 1280": "Пусто = 1280",
  "0 disables · blank = 25": "0 отключает · пусто = 25",
  "Comma-separated": "Через запятую",
  // budget-ok: field hint, wraps
  "Default for new devices": "По умолчанию для новых устройств",
  // budget-ok: field <label>, own line
  "Host tunnel IP": "IP туннеля на хосте",
  // budget-ok: popover row tooltip, wraps
  "Leg measured from this node: {v1} of {v2} probe packets lost.": "Замер с этой ноды: потеряно {v1} из {v2} проб.",
  // budget-ok: popover row tooltip, wraps
  "Leg measured from {v3}: {v1} of {v2} probe packets lost.": "Замер с {v3}: потеряно {v1} из {v2} проб.",
  // budget-ok: popover row tooltip, wraps
  "Round-trip latency to {v3}. Loss this way is measured by {v3}, which has not reported it.": "Круговая задержка до {v3}. Потери в эту сторону меряет {v3} — она их пока не сообщила.",
  "col|Drops": "Отброшено",
  "Drops": "Отброшено",
  "col|Latency": "Задержка",
  "(Loss {v1}%)": "(потери {v1}%)",
  "Leg quality · {v1}": "Качество плеча · {v1}",
  "Round trip": "Круговая",
  "min {v1} · max {v2}": "мин {v1} · макс {v2}",
  "Jitter": "Джиттер",
  "Worst probe": "Худшая проба",
  // budget-ok: bubble micro-label in a max-content column, measured 103px, no wrap or clip
  "Last loss": "Последняя потеря",
  // budget-ok: bubble hint, wraps
  "That is a single lost packet — the smallest amount this probe can measure. One is normal; watch whether it keeps happening.": "Это один потерянный пакет — минимум, который эта проба вообще может измерить. Один — норма; смотрите, повторяется ли.",
  // budget-ok: bubble footer, wraps
  "measured by pinging the far end of this link": "измеряется пингом дальнего конца этого канала",
  // budget-ok: appended to a popover row tooltip, wraps
  "Worst probe {v1}%.": "Худшая проба {v1}%.",
  // budget-ok: appended to a popover row tooltip, wraps
  "Last loss {v1} ago.": "Последняя потеря {v1} назад.",
  // budget-ok: appended to a popover row tooltip, wraps
  "Jitter {v1}ms.": "Джиттер {v1}мс.",
  // budget-ok: settings description, wraps
  "The client's packets reach the server but no handshake has ever completed — blocked at the door (likely DPI / MTU / wrong WireGuard or AmneziaWG params).": "Пакеты клиента доходят до сервера, но рукопожатие ни разу не завершилось — блокировка на входе (вероятно DPI / MTU / неверные параметры WireGuard или AmneziaWG).",
  // budget-ok: settings description, wraps
  "The tunnel keeps collapsing and being rebuilt: handshakes far more often than the 120s a healthy session renews at, from an endpoint that isn't moving. A device that simply has nothing to send is not flagged.":
    "Туннель постоянно рвётся и пересобирается: рукопожатия намного чаще, чем раз в 120 с, как обновляется здоровая сессия, и при этом адрес не меняется. Устройство, которому просто нечего передавать, не помечается.",
  // budget-ok: status reason sentence, wraps
  "the tunnel keeps collapsing and being rebuilt — the session won't hold, which is what a filtered or DPI'd connection looks like": "туннель постоянно рвётся и пересобирается — сессия не держится, так выглядит фильтруемое или DPI-подавленное соединение",
  // budget-ok: settings intro, wraps
  "Two ways a device can be under a filter, each independently switchable. Both raise the same {v1} badge — one is blocked at the door, the other gets in and can't stay. A device that simply has nothing to send is never flagged.":
    "Два способа обнаружить фильтрацию устройства, каждый включается отдельно. Оба поднимают один и тот же значок {v1}: в одном случае устройство не пускают на входе, в другом оно входит, но не может удержаться. Устройство, которому просто нечего передавать, не помечается никогда.",
  "Drops · {v1}": "Отброшено · {v1}",
  "{v1} of {v2} packets": "{v1} из {v2} пакетов",
  "{v1} of {v2}": "{v1} из {v2}",
  "Sending": "Отправка",
  "Receiving": "Приём",
  "queue full": "очередь",
  "no session": "нет сессии",
  "refused": "отклонено",
  "overflow": "переполнение",
  "Not counted": "Не учтено",
  // budget-ok: bubble footer, wraps
  "Loss over the last {v1} ({v2} probes of {v3} packets, {v4}-byte). Latency and jitter are from the newest probe.": "Потери за последние {v1} ({v2} проб по {v3} пакетов, {v4} байт). Задержка и джиттер — из последней пробы.",
  "Worst sample": "Худший замер",
  "dropped": "отброшено",
  // budget-ok: bubble micro-label in a max-content column, measured 103px, no wrap or clip
  "Last drop": "Последняя потеря",
  "Since boot": "С загрузки",
  "unit|/min": "/мин",
  "Dropped at the socket · {v1}": "Отброшено на сокете · {v1}",
  "in the last {v1}": "за последние {v1}",
  "Rate": "Темп",
  "per minute": "в минуту",
  "Backlog": "В очереди",
  "waiting": "ждут",
  "Since it started": "С запуска",
  // budget-ok: bubble footer, wraps
  "Packets that reached this server and were discarded because the proxy wasn't reading its socket fast enough. They never reach an interface, so no interface counter can show them.": "Пакеты дошли до сервера и были отброшены, потому что прокси не успевал читать свой сокет. До интерфейса они не доходят, поэтому счётчики интерфейсов их не видят.",
  "Since reset": "С обнуления",
  "Reset ✓": "Сброшено ✓",
  "Resetting…": "Сброс…",
  // budget-ok: button tooltip, wraps
  "Zero the counters and start measuring again from now": "Обнулить счётчики и начать измерять заново с этого момента",
  "Couldn't reset the counters.": "Не удалось сбросить счётчики.",
  "Clear this leg's probe window at both ends and start measuring again from now": "Очистить окно замеров на обоих концах и начать измерять заново с этого момента",
  "Couldn't reset the probe window.": "Не удалось очистить окно замеров.",
  "measured over the last {v1}": "замер за последние {v1}",
  "this node's own queues and datapath, not the path to the client": "собственные очереди и тракт ноды, а не путь до клиента",
  // budget-ok: bubble hint, wraps
  "Packets held for the other server were discarded because the link had no working session — it was down.": "Пакеты, ждавшие отправки другому серверу, отброшены: у канала не было рабочей сессии — он лежал.",
  // budget-ok: bubble hint, wraps
  "The program serving this interface didn't read its queue in time — local load, or it was restarting.": "Программа, обслуживающая интерфейс, не успевала читать свою очередь — локальная нагрузка или перезапуск.",
  // budget-ok: bubble hint, wraps
  "Packets waiting to go out were discarded before they could be sent.": "Пакеты, ждавшие отправки, отброшены, не успев уйти.",
  // budget-ok: bubble hint, wraps
  "Not counted: packets for clients that weren't connected, traffic to addresses no client owns, and traffic one client sent from outside its range. None of it is something a connected client lost.": "Не учтено: пакеты для клиентов, которые не были подключены, трафик на адреса, не принадлежащие ни одному клиенту, и трафик, который клиент отправил не со своего адреса. Подключённые клиенты ничего из этого не потеряли.",
  "Sends failed outright — no route out, or the other end's endpoint isn't known to this node yet.":
    "Отправка не удалась совсем: нет маршрута наружу или адрес другой стороны ноде ещё неизвестен.",
  // budget-ok: bubble hint, wraps
  "Packets arrived faster than this node could take them in — local load, not the path.": "Пакеты приходили быстрее, чем нода успевала их принять, — локальная нагрузка, а не путь.",
  // budget-ok: bubble hint, wraps
  "Packets came from a source outside the sender's allowed range, or were malformed — usually one misconfigured sender.": "Пакеты пришли с адреса вне разрешённого диапазона отправителя или были повреждены — обычно это один неверно настроенный отправитель.",
  "This node hasn't reported drop counters for this interface yet.": "Нода ещё не прислала счётчики потерь по этому интерфейсу.",
  "unit|ms": "мс",
  "(set at creation — delete & recreate to change)": "(задаётся при создании — меняется пересозданием)",

  // Interface detail: down / gone / lost
  "This interface is *down* on the node — its config below is read from the *.conf* (not live). The node reported: {reason}. Use *Start interface* — if the bring-up fails, the exact reason (port clash, a left-over kernel interface of the same name, an unsupported AmneziaWG parameter, …) shows here.":
    "Этот интерфейс *не поднят* на ноде — конфиг ниже прочитан из *.conf* (не живой). Нода сообщила: {reason}. Нажмите *Запустить интерфейс* — если поднять не удастся, точная причина (конфликт порта, оставшийся интерфейс ядра с тем же именем, неподдерживаемый параметр AmneziaWG, …) появится здесь.",
  "This interface is *down* on the node. Change the *Listen port* to a free one and *Save* — the panel will write the new port and restart the interface to bring it up.":
    "Этот интерфейс *не поднят* на ноде. Смените *Внешний порт* на свободный и нажмите *Сохранить* — панель запишет новый порт и перезапустит интерфейс.",
  "Interface *{iface}* is gone from {node} — the panel no longer sees it, so this view is *read-only* and shows the panel's saved config. {verdict} The only action here is *Restore interface*.":
    "Интерфейс *{iface}* пропал с {node} — панель его больше не видит, поэтому это представление *только для чтения* и показывает сохранённый конфиг панели. {verdict} Единственное доступное действие — *Восстановить интерфейс*.",
  "Its original server key is recoverable, so Restore recreates it cleanly and every device below reconnects with no changes.":
    "Исходный ключ сервера восстановим, поэтому восстановление пересоздаст его чисто, и все устройства ниже переподключатся без изменений.",
  "Its original server key can't be recovered, so Restore recreates it with a NEW key and the devices below must re-import a fresh config.":
    "Исходный ключ сервера восстановить нельзя, поэтому восстановление пересоздаст его с НОВЫМ ключом, и устройствам ниже понадобится импортировать свежий конфиг.",
  "Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — this view is *read-only*. Recreating it means a *new server key*, and every device below must *re-import* a fresh QR / config. The only action here is *Recreate and rekey interface*.":
    "Интерфейс *{iface}* пропал с {node}, и *ключ восстановить нельзя*, поэтому восстановить его не выйдет — это представление *только для чтения*. Пересоздание означает *новый ключ сервера*, и каждому устройству ниже придётся *импортировать заново* свежий QR или конфиг. Единственное доступное действие — *Пересоздать и сменить ключи*.",
  "Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — only recreated with a *new server key*. No device is on it, so no client is affected. The settings below are its *last saved config* — review them and recreate.":
    "Интерфейс *{iface}* пропал с {node}, и *ключ восстановить нельзя*, поэтому его можно только пересоздать с *новым ключом сервера*. Устройств на нём нет, так что клиентов это не затронет. Настройки ниже — это *последняя сохранённая конфигурация* интерфейса; проверьте их и пересоздайте.",
  "Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — only recreated with a *new server key*. Its *{count}* will be rekeyed once it's back, so *every client must re-import* a fresh QR / config. The settings below are its *last saved config* — review them and recreate.":
    "Интерфейс *{iface}* пропал с {node}, и *ключ восстановить нельзя*, поэтому его можно только пересоздать с *новым ключом сервера*. Как только он вернётся, ключи будут выданы заново — это *{count}*, поэтому *каждому клиенту нужен повторный импорт* свежего QR или конфига. Настройки ниже — это *последняя сохранённая конфигурация* интерфейса; проверьте их и пересоздайте.",
  "Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — only recreated with a *new server key*. Its *{count}* will be rekeyed once it's back, so *every client must re-import* a fresh QR / config. Review the settings below (inferred from the devices) and recreate.":
    "Интерфейс *{iface}* пропал с {node}, и *ключ восстановить нельзя*, поэтому его можно только пересоздать с *новым ключом сервера*. Как только он вернётся, ключи будут выданы заново — это *{count}*, поэтому *каждому клиенту нужен повторный импорт* свежего QR или конфига. Проверьте настройки ниже (выведены из устройств) и пересоздайте.",
  "Recreate and rekey interface": "Пересоздать и сменить ключи",
  "Devices affected": "Затронуто устройств",
  "This interface hasn't been reported in a snapshot yet.": "Этот интерфейс ещё не появлялся в снапшоте.",
  "Action failed on the node": "Действие не удалось на ноде",

  // Service controls
  "Stopped by you — Start it whenever you're ready": "Остановлен вами — запустите, когда будете готовы",
  "Start service": "Запустить",
  "Stop service": "Остановить",
  "Restart service": "Перезапустить",
  "Bring this interface up on the node": "Поднять этот интерфейс на ноде",
  "Take this interface down on the node (stays down until started)": "Опустить этот интерфейс на ноде (останется опущенным до запуска)",
  "Bounce this interface's service on the node (down then up)": "Перезапустить службу этого интерфейса на ноде (вниз, затем вверх)",
  "Take this WDTT server down (stays down until started)": "Остановить этот сервер WDTT (останется остановленным до запуска)",
  "Bounce this WDTT server on the node": "Перезапустить этот сервер WDTT на ноде",
  "Stop + remove this WDTT server and disconnect its devices": "Остановить и удалить этот сервер WDTT, отключив его устройства",
  "Stop + remove this csqtt server and disconnect its devices": "Остановить и удалить этот сервер csqtt, отключив его устройства",
  "Reachable via turn-proxy": "Доступен через turn-прокси",
  "Reachable via": "Доступен через",
  // budget-ok: Panel heading, own line
  "Unmanaged on this interface": "Не под управлением на этом интерфейсе",
  "Adopt all": "Принять все",
  "The node applies the take-over on its next sync": "Нода применит приём на следующей синхронизации",
  "This server is being *taken over* — the node stops the existing one and brings it back up under the panel with its original identity and devices. Its controls stay disabled until that finishes.":
    "Этот сервер *принимается* — нода останавливает существующий и поднимает его снова под панелью с исходной идентичностью и устройствами. До конца этого его управление остаётся выключенным.",
  "This node isn't reporting this server — it's gone from the box (a rebuild, or a node running a build without WDTT support).":
    "Нода не сообщает об этом сервере — он пропал с сервера (пересборка или нода со сборкой без поддержки WDTT).",
  "The node couldn't take this server over yet: *{err}*. It keeps trying — once that server is stopped, the take-over completes; otherwise the panel stops trying 5 minutes after the take-over started.":
    "Нода пока не смогла принять этот сервер: *{err}*. Она продолжает попытки — как только тот сервер будет остановлен, приём завершится; иначе через 5 минут после начала приёма панель прекратит попытки.",
  "The node could not take this server over: *{err}*. You do not need to stop it. The node tries again every minute for 5 minutes; after that you can take it over again.":
    "Нода не смогла принять этот сервер: *{err}*. Останавливать его не нужно. Нода пробует снова каждую минуту в течение 5 минут; потом его можно принять ещё раз.",
  "This server was wiped.": "Этот сервер был стёрт.",
  "Its identity is escrowed in your Encryption Vault, so it's held offline rather than coming back with a fresh key that would break every user. *Restore* to bring it back with its original identity, or *Recreate fresh* (every user re-imports).":
    "Его идентичность депонирована в вашем хранилище шифрования, поэтому он держится офлайн, а не возвращается со свежим ключом, который сломал бы всех пользователей. *Восстановить* — вернуть его с исходной идентичностью, или *Пересоздать заново* (все пользователи импортируют заново).",
  "Recreate fresh": "Пересоздать заново",
  "Recreating…": "Пересоздаю…",
  "Bring this WDTT server up on the node": "Поднять этот сервер WDTT на ноде",
  "Unavailable while the node is down": "Недоступно, пока нода не в строю",
  "not installed": "не установлен",
  "won’t survive a reboot": "не переживёт перезагрузку",
  "Every client on this interface will stop connecting with their current config. You must re-issue and re-distribute every QR code / config. The original key is discarded.":
    "Все клиенты этого интерфейса перестанут подключаться со своими текущими конфигами. Придётся перевыпустить и раздать каждый QR и конфиг. Исходный ключ отбрасывается.",
  "Key": "Ключ",

  // Docker bridge publishing
  "Creation requested — it applies on the node's next sync. This node runs on `bridge` networking, so this interface's UDP port isn't reachable from outside until you publish it on the host (otherwise devices won't handshake — rx stays 0).":
    "Создание запрошено — применится на следующей синхронизации ноды. Эта нода работает в режиме сети `bridge`, поэтому UDP-порт этого интерфейса недоступен снаружи, пока вы не опубликуете его на хосте (иначе устройства не сделают хендшейк — rx останется 0).",
  "1. Add under {key} in the node's docker-compose.yml": "1. Добавьте в {key} в docker-compose.yml ноды",
  "2. Apply (in the node's compose dir)": "2. Примените (в каталоге compose ноды)",
  "Re-installing the node with host networking avoids per-port publishing entirely.":
    "Переустановка ноды с сетью host избавляет от публикации портов вовсе.",
  "This docker node uses `bridge` networking — after creating you must publish this port in the node's `docker-compose.yml` ({ports}) and `up -d`, or clients can't reach it. (A host-networking node needs none of this.)":
    "Эта docker-нода работает в режиме сети `bridge` — после создания порт нужно опубликовать в `docker-compose.yml` ноды ({ports}) и выполнить `up -d`, иначе клиенты до него не достучатся. (Ноде с сетью host всё это не нужно.)",
  // budget-ok: confirm sheet title, 480px wide
  "Unlock to capture the rekeyed configs": "Откройте хранилище, чтобы сохранить перевыпущенные конфиги",

  // Delete
  "Interface deletion requested — the node tears it down on its next sync.":
    "Удаление интерфейса запрошено — нода снесёт его на следующей синхронизации.",
  "This permanently tears down *{iface}* on the node: the interface goes *down*, its *.conf and server key are removed*, and *every device's connection on this interface is destroyed*. Devices with no other connection are deleted from the panel and their configs/QRs stop working. This can't be undone.":
    "Это навсегда сносит *{iface}* на ноде: интерфейс *опускается*, его *.conf и ключ сервера удаляются*, и *все подключения устройств на этом интерфейсе уничтожаются*. Устройства без других подключений удаляются из панели, и их конфиги и QR перестают работать. Отменить нельзя.",

  // Mesh link details
  // budget-ok: field <label>, own line
  "Dial source IP": "IP источника для звонка",
  // budget-ok: field <label>, own line
  "Dial endpoint IP": "IP эндпоинта для звонка",
  "— {node}'s IP": "— IP ноды {node}",
  "These interfaces' client traffic exits the fleet through *{node}*{smart}.":
    "Клиентский трафик этих интерфейсов выходит из флота через *{node}*{smart}.",
  // budget-ok: clause inside wrapping prose
  " — smart-routed by destination": " — с умной маршрутизацией по назначению",
  "This is a panel-managed mesh link to *{node}*. It's created and torn down automatically as nodes are added or removed. To route a user interface's traffic out through this node, set that interface's egress to *Forward to {node}*.":
    "Это меш-линк до *{node}*, которым управляет панель. Он создаётся и сносится автоматически по мере добавления и удаления нод. Чтобы направить трафик пользовательского интерфейса через эту ноду, задайте её в выходе того интерфейса: *Переслать на {node}*.",
  "This is a panel-managed mesh link to *{node}*. On demand, a link exists while a forward, a smart rule or its own settings use it, and is removed an hour after nothing does. To route a user interface's traffic out through this node, set that interface's egress to *Forward to {node}*.": "Это меш-линк до *{node}*, которым управляет панель. В режиме «по требованию» линк существует, пока им пользуется пересылка, умное правило или его собственные настройки, и удаляется через час после того, как пользоваться перестанут. Чтобы направить трафик пользовательского интерфейса через эту ноду, задайте её в выходе того интерфейса: *Переслать на {node}*.",
  "Changing the *endpoint* or *port* will break the existing clients' connections; you will need to re-distribute the configs / QR codes.":
    "Смена *эндпоинта* или *порта* разорвёт соединения существующих клиентов; конфиги и QR придётся раздать заново.",

  // Server-key drift
  "*New server key adopted.* Re-issue and re-distribute the QR codes / configs — *subscribed users update automatically*.":
    "*Новый ключ сервера принят.* Перевыпустите и раздайте QR и конфиги — *у подписчиков всё обновится само*.",
  "*Restoring the original key…* The node reverts to its backed-up key on its next sync — existing clients keep working, no re-distribution.":
    "*Возвращаем исходный ключ…* Нода вернётся к своей резервной копии ключа на следующей синхронизации — существующие клиенты продолжат работать, раздавать заново ничего не нужно.",
  "*Original key restored.* The node reverted to its backed-up key — existing clients keep working, no re-distribution needed.":
    "*Исходный ключ возвращён.* Нода вернулась к резервной копии ключа — существующие клиенты продолжают работать, раздавать заново ничего не нужно.",
  "Restoring the original key": "Возвращаем исходный ключ",
  "The node is reverting this interface to its backed-up original server key on its next sync. Existing clients keep working — no re-distribution needed.":
    "Нода вернёт этот интерфейс к резервной копии исходного ключа сервера на следующей синхронизации. Существующие клиенты продолжат работать — раздавать заново ничего не нужно.",
  "Restore original key": "Вернуть исходный ключ",
  // budget-ok: faint hint under a button, wraps
  "Reverts to the backed-up key — existing clients keep working, no re-distribution.":
    "Возврат к резервной копии ключа — существующие клиенты продолжат работать, раздавать заново ничего не нужно.",
  "Adopt the new server key?": "Принять новый ключ сервера?",
  // budget-ok: drift button, row wraps
  "Adopt new key": "Принять новый ключ",
  "New server key adopted": "Новый ключ сервера принят",
  "*Restore failed.* The node couldn't revert to its backed-up key: {err} — try again, or adopt the new key instead.":
    "*Возврат не удался.* Нода не смогла вернуться к резервной копии ключа: {err} — попробуйте ещё раз или примите новый ключ.",
  "*Server key changed on the node.* This interface's server keypair was rotated directly on the server, so *every client's existing config / QR for this interface no longer connects*.":
    "*Ключ сервера изменён на ноде.* Пара ключей сервера этого интерфейса была сменена прямо на сервере, поэтому *ни один существующий конфиг или QR клиента для этого интерфейса больше не подключается*.",
  "The node kept a backup of the original key.": "Нода сохранила резервную копию исходного ключа.",
  "*The node no longer holds the original key* (it was re-created), so it can't be restored — only adopted.":
    "*Исходного ключа у ноды больше нет* (он был пересоздан), поэтому вернуть его нельзя — только принять новый.",
  "*Edited directly on the server.* The panel paused pushing these so your change survives — Adopt to keep the server value, or Restore to re-apply the panel's:":
    "*Правили прямо на сервере.* Панель приостановила отправку этих значений, чтобы ваше изменение уцелело — «Принять», чтобы оставить значение сервера, или «Вернуть», чтобы применить значение панели:",
  "on node =": "на ноде =",
  "Adopted the server value.": "Значение сервера принято.",
  "Restoring the panel value on the next sync.": "Значение панели вернётся на следующей синхронизации.",
  "Restore panel value": "Вернуть значение панели",

  // ── routing & blocking policy (js/routing.js) ──────────────────────────────────────────────────
  // Mode names stay recognisable: Force-DNS, SNI and MASQUERADE are the words an operator will search for,
  // so they are not translated. The prose around them is.
  "Host": "Хост",
  "cap|IP": "IP",
  "Matchable by domain — needs Force-DNS or SNI mode": "Совпадает по домену — нужен режим Force-DNS или SNI",
  "Matchable by IP range — works in every mode": "Совпадает по диапазону IP — работает в любом режиме",
  // budget-ok: hover caption
  "Large list — noticeable memory / reload on any node that routes it":
    "Большой список — заметная память и перезагрузка на любой ноде, которая его маршрутизирует",
  "View this list on GitHub": "Открыть этот список на GitHub",

  // The four routing modes (MODE_META)
  // budget-ok: mode-card title, own line
  "Default routing": "Обычная маршрутизация",
  "IP only": "Только IP",
  "no host layer": "без слоя хостов",
  // budget-ok: mode-card line, wraps
  "Just the always-on IP layer — no domain matching added": "Только всегда включённый слой IP — совпадений по доменам не добавляется",
  "Simplest & most robust · never touches DNS · carries all traffic (calls, UDP, QUIC)":
    "Проще и надёжнее всего · не трогает DNS · несёт весь трафик (звонки, UDP, QUIC)",
  "Can't separate services that share IPs (YouTube vs Google), no Host routing":
    "Не разделяет сервисы с общими IP (YouTube и Google), маршрутизации по хосту нет",
  "Blocks by IP / threat-feed only — domain content filters can't apply":
    "Блокирует только по IP и фидам угроз — доменные фильтры не применяются",
  "Matches by destination IP (GeoIP / ASN) — routing never depends on DNS, so your clients' DoH, DoT and plain DNS all keep working untouched. Simplest and most robust; it just can't separate services that share IPs (YouTube vs Google), and a CDN category catches everything behind it.":
    "Совпадает по IP назначения (GeoIP / ASN) — маршрутизация не зависит от DNS, поэтому DoH, DoT и обычный DNS клиентов работают нетронутыми. Самый простой и надёжный вариант; но он не разделяет сервисы с общими IP (YouTube и Google), а категория CDN ловит всё, что за ней стоит.",
  "Force-DNS": "Force-DNS",
  "Host via DNS": "Хост через DNS",
  "host layer · via DNS": "слой хостов · через DNS",
  "Adds domain matching by resolving your clients' DNS through the node":
    "Добавляет совпадение по доменам, разрешая DNS клиентов через ноду",
  "Per-service precise · fills before the first connection (no first-hit miss)":
    "Точность · заполняется до первого соединения (промаха на первом нет)",
  "Intercepts & downgrades client DNS — a client on encrypted DNS is flagged, not blocked":
    "Перехватывает и понижает DNS клиента — клиента на шифрованном DNS помечает, но не блокирует",
  "Enforces domain block lists by DNS, before the first connection":
    "Применяет доменные списки блокировки через DNS — ещё до первого соединения",
  "A blocked site that shares its address with an allowed one stays reachable":
    "Заблокированный сайт на одном адресе с разрешённым остаётся доступным",
  // budget-ok: mode-card bullet, wraps
  "Long block lists cost CPU per DNS query — keep them small (≈100k domains)":
    "Длинные списки блокировки дорогие для CPU на каждый DNS-запрос — держите их небольшими (≈100 тыс. доменов)",
  "Kernel SNI": "Kernel SNI",
  "Host via SNI": "Хост через SNI",
  "host layer · SNI in-kernel": "слой хостов · SNI в ядре",
  "Scans the TLS SNI in-kernel — client DNS stays private": "Читает SNI из TLS в ядре — DNS клиента остаётся приватным",
  "Daemonless & parallel per-CPU · lightest at high connection rates":
    "Без демона, параллельно по ядрам · лучший при большом числе соединений",
  // budget-ok: mode-card bullet, wraps
  "Wins stability and high-connection-rate CPU over Hybrid":
    "Выигрывает у Hybrid по стабильности и по CPU при большом числе соединений",
  "Can also match a longer name that carries the site inside it · needs xt_string + ipset on the node":
    "Может совпасть и с более длинным именем, внутри которого есть этот сайт · нужны xt_string и ipset на ноде",
  "Blocks a site by name: each connection to it is refused, never its address":
    "Блокирует сайт по имени: отказ получает каждое соединение с ним, но не его адрес",
  // budget-ok: mode-card bullet, wraps
  "Domain block lists are too long for the kernel — use Force-DNS or Hybrid for them":
    "Доменные списки блокировки слишком длинные для ядра — для них выбирайте Force-DNS или Hybrid",
  "Hybrid SNI": "Hybrid SNI",
  "host layer · SNI in userspace": "слой хостов · SNI в userspace",
  "Parses the TLS SNI in a small helper — client DNS stays private":
    "Разбирает SNI из TLS в помощнике — DNS клиента остаётся приватным",
  // budget-ok: a wrapping bullet in the routing-mode card, and 1 char over. It is also SHORTER than the
  // string this replaces ("… · умеет regex · …", 78 chars), which shipped and fit — dropping the regex
  // claim shortened the Russian while the English key shrank more, which is the whole "breach".
  "Precise parsed-SNI matching · unbothered by big lists":
    "Точное совпадение по разобранному SNI · не боится больших списков",
  "Has fewer kernel deps, wins accuracy over Kernel":
    "Меньше зависит от ядра, выигрывает у Kernel по точности",
  "Runs a helper process — if it stops, traffic still flows but learning and name blocks pause":
    "Держит процесс-помощник — если он остановится, трафик пойдёт, но обучение и блокировка по имени встанут",
  "Enforces domain block lists per connection — other sites on a blocked site's address stay reachable":
    "Применяет доменные списки блокировки к каждому соединению — другие сайты на адресе заблокированного остаются доступны",
  "Routes by hostname by parsing the SNI from each TLS handshake in a small userspace helper, so your clients' DNS — DoH, DoT or plain — is never touched, observed or downgraded: the connection stays encrypted end-to-end. Parses the real SNI field (precise, fine with very large lists). Learns each destination on its first connection (a brand-new host routes on the next one). A blocked name is refused on every connection and its address stays open to other sites. QUIC / HTTP3 is dropped, so browsers use TLS over TCP, which is read; names hidden by ECH fall back to IP rules.":
    "Маршрутизирует по имени хоста, разбирая SNI из каждого TLS-рукопожатия в маленьком помощнике в userspace, поэтому DNS клиентов — DoH, DoT или обычный — не трогается, не просматривается и не понижается: соединение остаётся зашифрованным от края до края. Разбирает настоящее поле SNI (точно, спокойно к очень большим спискам). Узнаёт каждое назначение на первом соединении (совсем новый хост маршрутизируется со следующего). Заблокированное имя получает отказ на каждом соединении, а его адрес остаётся открыт для других сайтов. QUIC / HTTP3 отбрасывается, поэтому браузеры переходят на TLS поверх TCP, который читается; имена, скрытые ECH, маршрутизируются по правилам для IP.",

  // The IP-learning explainer (Trich: *emphasis* travels inside the string)
  "A host's name is only visible once its connection starts, so the *first* connection to a brand-new host has already left on the default path before it can be routed. The engine learns that host's IP and *resets that one connection* so the client instantly reconnects on the correct route — that's the *new hosts rerouted* count; every later connection matches by IP and is never reset.":
    "Имя хоста видно только после начала соединения, поэтому *первое* соединение с совершенно новым хостом уже ушло по маршруту по умолчанию, прежде чем его можно было направить. Движок узнаёт IP этого хоста и *сбрасывает именно это соединение*, чтобы клиент мгновенно переподключился по верному маршруту — это и есть счётчик *новых хостов перенаправлено*; каждое следующее соединение совпадает по IP и уже не сбрасывается.",
  "The *records* toggle (the database icon) controls *IP learning*. Each IP is remembered by *category* (not by domain), so it stays valid even if you later change that category's lists or custom domains. Nothing is kept forever: *On* (default) holds a learned IP for about *1 hour*, so repeat connections route instantly. *Off* keeps the node *fresh* — an IP is held only about *2 minutes*, so a host whose address rotates is never routed on a stale IP (at a little extra CPU, as more connections are re-scanned). Once it expires, the IP is simply re-learned on the next connection.":
    "Переключатель *записей* (иконка базы) управляет *обучением по IP*. Каждый IP запоминается по *категории* (а не по домену), поэтому остаётся верным, даже если вы потом поменяете списки этой категории или свои домены. Ничто не хранится вечно: *Вкл* (по умолчанию) держит выученный IP около *часа*, чтобы повторные соединения шли мгновенно. *Выкл* держит ноду *свежей* — IP живёт всего около *2 минут*, поэтому хост с меняющимся адресом никогда не маршрутизируется по устаревшему IP (ценой небольшого расхода CPU: больше соединений пересканируется). Когда срок истекает, IP просто выучивается заново на следующем соединении.",

  // Reset dialog
  "Reset learned IPs": "Сбросить выученные IP",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Reset all routing": "Сбросить всю маршрутизацию",
  "*Reset learned IPs* clears only the IPs this node has learned from SNI so far — its tables and lists stay in place and it re-learns as traffic flows. *Reset all routing* wipes the smart-routing tables, learned IPs and cached lists, then rebuilds from scratch and re-pulls every list from the panel; routing may blip for a few seconds.":
    "*Сбросить выученные IP* очищает только те IP, которые нода успела выучить из SNI — её таблицы и списки остаются на месте, и она снова учится по мере трафика. *Сбросить всю маршрутизацию* стирает таблицы умной маршрутизации, выученные IP и кэш списков, затем пересобирает всё с нуля и заново тянет каждый список с панели; маршрутизация может моргнуть на несколько секунд.",
  "Type {learn} or {all} to confirm your action": "Введите {learn} или {all} для подтверждения",
  "Enabled on": "Включено на",

  // Blocking catalog
  "Loading block catalog…": "Загружаю каталог блокировок…",
  "Content filtering": "Контент-фильтрация",
  // budget-ok: group heading on its own line
  "Traffic & abuse": "Трафик и ограничения",
  "— built-in": "— встроенные",
  "No content-filter categories are enabled on this node yet — turn them on in {where}.":
    "На этой ноде пока не включена ни одна категория контент-фильтрации — включите их в {where}.",
  // budget-ok: inline link inside wrapping prose
  "Settings ▸ Routing & Blocking": "Настройки ▸ Маршрутизация",
  "No IP list in this category — domain lists can't match in {mode}. Use Force-DNS / Hybrid-SNI, or add an IP list.":
    "В этой категории нет списка IP — доменные списки не совпадают в режиме «{mode}». Используйте Force-DNS / Hybrid-SNI или добавьте список IP.",
  // budget-ok: toolbar button, row has a grow spacer
  "Add list": "Добавить список",
  "Search lists…": "Поиск по спискам…",
  // budget-ok: sheet title, 520px wide
  "New block category": "Новая категория блокировки",
  // budget-ok: input placeholder in a 520px sheet
  "e.g. Corporate block": "например, Корпоративная блокировка",
  "Add lists next — the category matches by domain or IP depending on the lists you pick.":
    "Дальше добавьте списки — категория совпадает по домену или по IP в зависимости от выбранных списков.",
  "A category with that name already exists.": "Категория с таким именем уже есть.",
  "Recommended presets": "Рекомендуемые наборы",
  "Provider catalog": "Каталог провайдера",
  "Lists from {v1}": "Списки {v1}",
  "{v1} is still downloading its list catalog — its lists appear here when it finishes.": "{v1} ещё загружает каталог списков — они появятся здесь, когда загрузка закончится.",
  "{v1} could not download its list catalog — retry it in Settings ▸ Geo data providers.": "Не удалось загрузить каталог списков {v1} — повторите в «Настройки ▸ Провайдеры гео-данных».",
  "Domains blocked in Russia — the RKN registry, filtered": "Домены, заблокированные в России, — реестр РКН после фильтрации",
  "IP addresses blocked in Russia, merged into ranges": "IP-адреса, заблокированные в России, в виде диапазонов",
  "Community list: sites RKN does not block that refuse visitors from Russia": "Список сообщества: сайты, которые РКН не блокирует, но которые не пускают посетителей из России",
  "Community list: networks RKN does not block that refuse addresses from Russia": "Список сообщества: сети, которые РКН не блокирует, но которые не пускают адреса из России",
  "Discord's networks": "Сети Discord",
  // budget-ok: toast, wraps

  // Routing rules
  // budget-ok: field <label> / disclosure title, own line
  "Routing rules": "Правила маршрутизации",
  // budget-ok: label suffix, wraps with the label
  // the rule-list label, picked by the node's engine — IP-only and Kernel-SNI arbitrate by ROW ORDER
  "— the most specific rule wins": "— выигрывает самое точное правило",
  "— the first matching rule wins": "— выигрывает первое совпадение",
  "Node default ({v1})": "Как у ноды ({v1})",
  "Direct (this node)": "Напрямую (эта нода)",
  "Remove rule": "Удалить правило",
  // budget-ok: confirm body, wraps
  "This rule routes {v1}. Removing it here is not written to the node until you save the interface.":
    "Это правило маршрутизирует {v1}. Удаление здесь попадёт на ноду только после сохранения интерфейса.",
  // budget-ok: toolbar button, row has a grow spacer
  "Add rule": "Добавить правило",
  "Everything else": "Всё остальное",
  "“Everything else → Block” stops each new connection before its site name is read, so the rules above that match by site name never take effect: those sites are blocked too. Route them by address (an IP range or a network) instead, or block by name only what you don't want.":
    "«Всё остальное → Заблокировать» останавливает каждое новое соединение раньше, чем прочитано имя сайта, поэтому правила выше, срабатывающие по имени сайта, не действуют: эти сайты тоже блокируются. Направьте их по адресу (диапазон IP или сеть) или блокируйте по имени только то, что не нужно.",
  // A rule whose destination has been removed from the panel. «Указывает в никуда» is the plain reading of
  // a control that renders blank while a real choice sits in the store.
  "{v1} pointing nowhere": "указывают в никуда: {v1}",
  "This node itself": "Сама эта нода",
  "This interface is set to forward everything to the node it is already on, which cannot work — the traffic would leave by this node's own address anyway. Choose another destination.":
    "Этот интерфейс настроен пересылать всё на ту же ноду, на которой он и находится, а так не получится — трафик всё равно выйдет собственным адресом этой ноды. Выберите другое назначение.",
  "A node that is no longer here": "Ноды больше нет",
  "This interface forwards everything to a node that is not in this panel any more, so it routes nothing and its clients leave by this node's own address. Choose another destination.":
    "Этот интерфейс отправляет весь трафик на ноду, которой в панели больше нет, поэтому он не маршрутизирует ничего, и его клиенты выходят собственным адресом этой ноды. Выберите другое назначение.",
  "An exit that is no longer here": "Выхода больше нет",
  "This rule forwards to a node that is not in this panel any more, so it routes nothing and traffic takes the next matching rule instead. Choose another destination, or delete the rule.":
    "Это правило направляет на ноду, которой в панели больше нет: оно ничего не маршрутизирует, и трафик уходит по следующему подходящему правилу. Выберите другое назначение или удалите правило.",
  "This rule leaves by an exit that is not on this node any more, so it routes nothing and traffic takes the next matching rule instead. Choose another destination, or delete the rule.":
    "Это правило выходит через выход, которого на этой ноде больше нет: оно ничего не маршрутизирует, и трафик уходит по следующему подходящему правилу. Выберите другое назначение или удалите правило.",
  "Matched by domain — needs Force-DNS or Hybrid-SNI mode": "Совпадает по домену — нужен режим Force-DNS или Hybrid-SNI",
  "Domain list — needs Force-DNS or Hybrid-SNI mode": "Список доменов — нужен режим Force-DNS или Hybrid-SNI",
  "IP list — works in every mode": "Список IP — работает в любом режиме",
  // budget-ok: inline lint under a rule row, wraps
  "can't exit via itself": "не может выходить через себя",
  "add at least one address, domain or pattern": "добавьте хотя бы один адрес, домен или шаблон",
  // budget-ok: a foot lint under a field, wraps
  "This text hasn't been applied yet — press </> to apply it, or Escape to discard.":
    "Этот текст ещё не применён — нажмите </>, чтобы применить, или Escape, чтобы отменить.",
  "Text typed into this rule hasn't been added yet — press Enter to add it, or clear it.":
    "Текст, набранный в правиле, ещё не добавлен — нажмите Enter, чтобы добавить его, или сотрите.",
  // a list cannot hold a list — cascade_plan expands one, it never recurses
  "A list can't contain another list — add its addresses here instead":
    "Список не может содержать другой список — добавьте его адреса сюда",
  // budget-ok: hover caption

  // Egress
  "Outbound (egress) interface": "Интерфейс выхода (egress)",
  // decision B1, second pass: the NAT pin is no longer in the "where does traffic go" list at all — it
  // routes nothing, and read there it was taken twice for a milder way of leaving by a card.
  "Leave by a device": "Выход через устройство",
  "val|Network card": "Сетевая карта",
  // ⚠️ THE HEADING DOES NOT NAME A CARD. Third attempt: the first two ("Direct — source from eth2", then
  // "NAT source card") both led with the device and were both read as "send traffic out that card". In
  // Russian it was worse than in English — a bare `карта` reads as MAP first, and `карточка` is already
  // this panel's word for a UI card, so "Карта для адреса NAT" said something close to "map for the NAT
  // address". Naming the ACT drops the ambiguous noun entirely.
  "Extra NAT": "Дополнительный NAT",
  // the exit's typed gateway — cards only, and blank means "use the one the node detected".
  "Gateway": "Шлюз",
  "Detected: {v1}": "Определён: {v1}",
  "This doesn't send traffic out that card. It only changes the source address of traffic that already leaves by it — use it when you route to that card yourself, outside the panel. To leave by a card, pick it under “Leave by a device”.":
    "Это не отправляет трафик через сетевую карту. Оно лишь меняет адрес источника у трафика, который и так через неё уходит — нужно, если вы сами маршрутизируете на эту карту, вне панели. Чтобы выходить через карту, выберите её в «Выход через устройство».",
  "This node's traffic leaves by {v2}, not {v1}, so this rule can never match and clients would leave with no NAT at all. Choose “Off”, or {v2} — unless you route to {v1} yourself.":
    "Трафик этой ноды уходит через {v2}, а не через {v1}, поэтому правило никогда не сработает и клиенты будут выходить вообще без NAT. Выберите «Выключен» или {v2} — если только вы сами не маршрутизируете в {v1}.",
  "Leaves as {v1}. That source belongs to the exit, so every interface using it shares one — change it under Settings → Network.":
    "Уходит с адреса {v1}. Этот источник принадлежит exit'у, поэтому он общий для всех интерфейсов, которые им пользуются — изменить можно в Настройках → Сеть.",
  "Leaves as whichever address the node picks on {v1}. Pin one on the exit under Settings → Network.":
    "Уходит с того адреса, который на {v1} выберет сама нода. Закрепить конкретный можно у exit'а в Настройках → Сеть.",
  // the Advanced section is now two named groups: the protocol's own settings, and the extra NAT.
  "WireGuard settings": "Настройки WireGuard",
  "AmneziaWG settings": "Настройки AmneziaWG",
  // `Выключен` agrees with NAT (m.), not with `карта` (f.) — the old "Не закреплена" was gendered to a noun
  // the heading no longer has. "pinned" was our implementation's metaphor anyway, never the operator's.
  "val|Off": "Выключен",
  "Leave by a device on this node, channel everything through another node, or route per-destination (smart).":
    "Выходить через устройство на этой ноде, направить весь трафик через другую ноду или маршрутизировать по назначению (smart).",
  "Leave normally, channel everything through another node, or route per-destination (smart).":
    "Выходить обычным путём, направить весь трафик через другую ноду или маршрутизировать по назначению (smart).",
  "Leave by a device on this node, or route per-destination (smart).":
    "Выходить через устройство на этой ноде или маршрутизировать по назначению (smart).",
  "Leave normally, or route per-destination (smart).":
    "Выходить обычным путём или маршрутизировать по назначению (smart).",
  "Outbound (egress) IP": "IP выхода (egress)",
  "Auto (MASQUERADE)": "Авто (MASQUERADE)",
  "Forward to node (cascade)": "Переслать на ноду (каскад)",
  "Forward to {node}": "Переслать на {node}",
  "Per-destination smart routing": "Умная маршрутизация по назначению",
  "Exit via WARP": "Выход через WARP",
  "Exit via a custom config": "Выход через свой конфиг",
  "Uncategorised": "Без категории",
  "Custom interface…": "Свой интерфейс…",
  "Ways out of {v1}": "Выходы ноды {v1}",
  "Every way *{v1}* can leave that isn't its own address. WARP accounts, pasted profiles and dial-in exits are created under Settings → WARP & exits; the devices below the line are this node's own, or names you add here.":
    "Всё, через что *{v1}* может выходить, кроме собственного адреса. Аккаунты WARP, вставленные профили и обратные выходы создаются в разделе «Настройки → WARP и выходы»; устройства ниже — собственные устройства этой ноды или имена, добавленные здесь.",
  "val|WARP+": "WARP+",
  "WARP exit": "Выход WARP",
  "WARP+ exit": "Выход WARP+",
  "Custom exit": "Свой выход",
  "val|Edit": "Изменить",
  "Exit IP": "IP выхода",
  "Connect from": "Подключаться с",
  "Auto ({v1})": "Авто ({v1})",
  "The tunnel's own address — traffic leaves as this.": "Собственный адрес туннеля — трафик уходит под ним.",
  "This node has never reported an IP address for this device. If it doesn't have one, traffic sent through it is thrown away on the way out, and nothing here will look wrong. Type the address in if you know it.":
    "Нода ни разу не сообщила IP-адрес этого устройства. Если адреса у него нет, трафик через него выбрасывается по дороге, и здесь ничто на это не укажет. Впишите адрес, если знаете его.",
  "Configuration": "Конфигурация",
  "Edit it here or paste a replacement. IPv4 only — the v6 half is dropped, and routing lines are ignored because this node decides its own. The PrivateKey line is a placeholder: leave it and the stored key is kept, replace it and the new one is used.":
    "Редактируйте здесь или вставьте другой. Только IPv4 — часть с v6 отбрасывается, строки маршрутизации игнорируются: нода решает это сама. Строка PrivateKey — заглушка: оставьте её, и сохранённый ключ останется прежним; замените — будет использован новый.",
  "A free account is registered without one. Paste a key from the WARP mobile app to upgrade this exit to WARP+.":
    "Без ключа регистрируется бесплатный аккаунт. Вставьте ключ из мобильного приложения WARP, чтобы поднять этот выход до WARP+.",
  "{v1} is removed from this node and its tunnel comes down. The profile and its key are deleted from the panel — you would have to paste it again.":
    "{v1} будет удалён с этой ноды, туннель опустится. Профиль и его ключ удаляются из панели — вставлять придётся заново.",
  "{v1} is removed from this node and its tunnel comes down. Its Cloudflare account is dropped with it: re-adding one registers a new account, and the address websites see may change.":
    "{v1} будет удалён с этой ноды, туннель опустится. Его аккаунт Cloudflare при этом не сохраняется: при повторном добавлении регистрируется новый аккаунт, и адрес, который видят сайты, может смениться.",
  "No exits on this node yet. Register a free Cloudflare account, paste a WireGuard profile from somewhere else, or add a dial-in exit for an upstream that connects to this node.":
    "На этой ноде пока нет выходов. Зарегистрируйте бесплатный аккаунт Cloudflare, вставьте профиль WireGuard откуда-то ещё или добавьте обратный выход — для апстрима, который сам подключается к этой ноде.",
  "val|Unsaved": "Не сохранён",
  "Refused: {v1}": "Отклонён: {v1}",
  "This node hasn't reported a device by this name.": "Нода не сообщала об устройстве с таким именем.",
  "Up on the node.": "Поднят на ноде.",
  "The node reports this device is not up.": "Нода сообщает, что устройство не поднято.",
  "val|Type": "Тип",
  "Used by": "Кто использует",
  "Leaves as": "Уходит как",
  "val|Untitled": "Без названия",
  "val|unusable": "недоступен",
  "val|Discovered": "Обнаружен",
  "val|Custom": "Свой",
  "all traffic": "весь трафик",
  "This node's default": "Умолчание этой ноды",
  "anything not pinned elsewhere": "всё, что не закреплено отдельно",
  "val|Not used": "Не используется",
  "Turning it off sends these out directly — they keep the selection.":
    "Если выключить, они пойдут напрямую — выбор при этом сохранится.",
  "Remove this interface?": "Удалить этот интерфейс?",
  "{v1} is a name you added, and this node has never reported a device called that — removing it takes it out of every exit list. Nothing on the box is touched.":
    "{v1} — это имя, которое добавили вы, и нода никогда не сообщала об устройстве с таким именем. Удаление уберёт его из всех списков выходов. На самой машине ничего не меняется.",
  "This node reports no devices that could be an exit, and nothing has been added by hand.":
    "Нода не сообщает ни об одном устройстве, годном для выхода, и вручную ничего не добавлено.",
  "A device this node hasn't reported. Add it if you know it is there — nothing is checked until the node next syncs.":
    "Устройство, о котором нода не сообщала. Добавьте, если знаете, что оно есть — проверка произойдёт при следующей синхронизации.",
  "Add an interface by name": "Добавить интерфейс по имени",
  "Manage…": "Управление…",
  "Couldn't save": "Не удалось сохранить",
  "Title — optional": "Название — необязательно",
  "Rename": "Переименовать",
  "Remove this exit?": "Удалить этот exit?",
  "Delete?": "Удалить?",
  "val|Yes": "Да",
  "val|No": "Нет",
  "Answer the question on this row first.": "Сначала ответьте на вопрос в этой строке.",
  "val|Add": "Добавить",
  "val|Cancel": "Отмена",
  "A tunnel something else on this node runs that it hasn't reported — a proxy's TUN, a WireGuard client. It is added to this node's exits and chosen here.":
    "Туннель, который поднимает что-то другое на этой ноде и о котором она не сообщила — TUN прокси, клиент WireGuard. Он добавится в exit'ы этой ноды и будет выбран здесь.",
  "not up": "не поднят",
  "{v1} — {v2}": "{v1} — {v2}",
  "Turned off": "Выключен",
  "{v1} is turned off. Switch it on first, then choose it.": "{v1} выключен. Сначала включите его, потом выбирайте.",
  "Choose which exit this interface leaves by.": "Выберите, через какой exit выходит этот интерфейс.",
  "Choose which exit this rule leaves by.": "Выберите, через какой exit выходит это правило.",
  "That exit no longer exists — traffic goes out directly. Choose another, or add it back under Settings → Network.":
    "Этого exit'а больше нет — трафик уходит напрямую. Выберите другой или добавьте его снова в Настройках → Сеть.",
  "This exit is turned off — traffic goes out directly until it is turned back on. The interface keeps this selection.":
    "Этот exit выключен — пока его не включат обратно, трафик уходит напрямую. Интерфейс сохраняет выбор.",
  "This exit's device can't be used right now — traffic goes out directly. Settings → Network says why.":
    "Устройство этого exit'а сейчас использовать нельзя — трафик уходит напрямую. Причина указана в Настройках → Сеть.",
  // which SOURCE the chosen exit leaves as — reported here, edited on the exit record itself.
  // §7 — a NIC pinned for NAT that the routing does not use. "Авто" is the word `val|Auto` /
  // `Auto ({v1})` put in the dropdown this sentence points at, so the two agree on screen.
  "exit →": "exit →",
  "exit — removed": "exit — удалён",
  "Not a usable device name — up to 15 characters: letters, digits, dot, dash or underscore.":
    "Такое имя устройства не подходит — до 15 символов: буквы, цифры, точка, дефис или подчёркивание.",
  "This exit is turned off — traffic goes out directly, and the interface keeps the selection":
    "Этот exit выключен — трафик уходит напрямую, интерфейс сохраняет выбор",
  "This exit's device can't be used — traffic goes out directly, and the interface keeps the selection":
    "Устройство этого exit'а использовать нельзя — трафик уходит напрямую, интерфейс сохраняет выбор",
  // The card's three verdicts. `nic` is "we have no data", not a claim about the card.
  "This node hasn't said which of its network cards have a gateway yet. Update the node, and a card that has one can be used as an exit.":
    "Эта нода ещё не сообщила, у каких из её сетевых карт есть шлюз. Обновите ноду — и карту со шлюзом можно будет использовать как exit.",
  "This node reports no gateway for {v1}, so there's no way off the box through it. Give it a default route on the node, or set the gateway on the exit under Settings → Network.":
    "Нода не сообщает шлюз для {v1}, поэтому выйти через {v1} с машины нельзя. Задайте на ноде маршрут по умолчанию или укажите шлюз у exit'а в Настройках → Сеть.",
  "That's already where this node's traffic leaves, so choosing it would change nothing — and it would report no traffic of its own. Leave the outbound interface on Auto instead.":
    "Через эту карту трафик ноды и так уходит, так что выбор ничего не изменит — и собственного трафика карта показывать не будет. Оставьте интерфейс выхода на «Авто».",
  "Leaves this node through {v1}": "Выходит с этой ноды через {v1}",
  "The exit this interface was set to is gone — traffic goes out directly, and the interface keeps the selection":
    "Указанного для этого интерфейса exit'а больше нет — трафик уходит напрямую, выбор сохраняется",
  "{v1} — external exits": "{v1} — внешние выходы",
  "Register with WARP": "Зарегистрировать WARP",
  "state|On": "Вкл",
  "Default exit": "Выход по умолчанию",
  "— where traffic leaves by": "— через что уходит трафик",
  "default exit": "выход по умолчанию",
  "Default ({v1})": "По умолчанию ({v1})",
  "val|Default": "по умолчанию",
  "How *{v1}* leaves for the internet by default, and as which address. An interface that makes its own choice keeps it — these apply to the ones set to Auto, and to traffic cascaded in from other nodes.":
    "Как *{v1}* по умолчанию выходит в интернет и под каким адресом. Интерфейс, сделавший свой выбор, его сохраняет — это применяется к тем, что стоят на «Авто», и к трафику, пришедшему каскадом с других нод.",
  "No exits on this node yet — add one under External exits to offer it here.":
    "На этой ноде пока нет exit'ов — добавьте его в разделе «Внешние exit'ы», чтобы он появился здесь.",
  "Restore from vault": "Восстановить из хранилища",
  "Restoring — the node applies it on its next sync.": "Восстанавливаем — нода применит это на следующей синхронизации.",
  "No escrowed key is stored for this.": "Для этого не сохранён ключ в хранилище.",
  "No escrowed key is stored for this exit.": "Для этого exit'а не сохранён ключ в хранилище.",
  "Retrying in {v1}.": "Повтор через {v1}.",
  "{v1} min": "{v1} мин",
  "{v1} s": "{v1} с",
  "This node has no key for this exit. Restore the escrowed one to keep the same address, or leave it to register a new account.":
    "У этой ноды нет ключа для этого exit'а. Восстановите сохранённый, чтобы адрес не изменился, либо оставьте как есть — будет зарегистрирован новый аккаунт.",
  "val|WARP": "WARP",
  "No nodes yet — enroll a node to give it a way out that isn't its own address.":
    "Нод пока нет — подключите ноду, чтобы дать ей путь наружу, отличный от её собственного адреса.",
  "This node isn't dialling out anywhere yet, so there's nothing to offer. Register with WARP or paste a profile instead — or type a device name if you run one.":
    "Эта нода пока никуда не подключается наружу, поэтому предлагать нечего. Зарегистрируйте WARP или вставьте профиль — либо введите имя устройства, если оно у вас есть.",
  "This node already runs that device for one of its own exits — pick that exit instead.":
    "Эта нода уже поднимает это устройство для одного из своих exit'ов — выберите тот exit.",
  "WARP+ licence key": "Ключ WARP+",
  "Paste a custom config": "Вставить свой конфиг",
  // dial-in exits (docs/LISTEN-EXIT-PLAN.md) and exit kinds by name (SOCKS5-EXIT-PLAN T6)
  "WARP & exits": "WARP и выходы",
  // SOCKS5 exits (1.8.11 S10 / SOCKS5-EXIT-PLAN §6)
  "Add a SOCKS5 proxy": "Добавить прокси SOCKS5",
  "A DNS server set for an interface that leaves by this exit is not used — the proxy resolves.": "DNS-сервер, заданный для интерфейса, который выходит через этот выход, не используется — имена разрешает прокси.",
  "A residential proxy may change its exit IP between checks — that is the provider, not a fault.": "Резидентный прокси может менять IP выхода между проверками — это особенность провайдера, а не сбой.",
  "A test is already running on this node — try again in a moment.": "На этой ноде уже идёт проверка — повторите через минуту.",
  "Cloudflare WARP accounts, WireGuard profiles from anywhere else, SOCKS5 proxies, and dial-in exits — an upstream such as a router behind NAT that connects to this node. Websites see the exit rather than this node.": "Аккаунты Cloudflare WARP, профили WireGuard откуда угодно ещё, прокси SOCKS5 и обратные выходы — апстрим вроде роутера за NAT, который сам подключается к этой ноде. Сайты видят этот выход, а не эту ноду.",
  "Exit via a SOCKS5 proxy": "Выход через прокси SOCKS5",
  "host:port:user:password": "хост:порт:пользователь:пароль",
  "Last check by the node:": "Последняя проверка нодой:",
  "Logged in.": "Вход выполнен.",
  "Logged in. Sites see {v1}.": "Вход выполнен. Сайты видят {v1}.",
  "Logged in. Sites see {v1} ({v2}).": "Вход выполнен. Сайты видят {v1} ({v2}).",
  "Names are looked up by the proxy, not here: clients on this exit get stand-in addresses (198.19.x.x) that the proxy turns back into the name — so sites see a location that matches the exit. An app that keeps a stand-in address longer than a second can fail to connect once, after the exit restarts.": "Имена разрешает прокси, а не эта нода: клиенты этого выхода получают подставные адреса (198.19.x.x), которые прокси превращает обратно в имя, — поэтому сайты видят местоположение, совпадающее с выходом. Приложение, которое держит подставной адрес дольше секунды, может один раз не подключиться после перезапуска выхода.",
  "No exits on this node yet. Register a free Cloudflare account, paste a WireGuard profile from somewhere else, add a SOCKS5 proxy, or add a dial-in exit for an upstream that connects to this node.": "На этой ноде пока нет выходов. Зарегистрируйте бесплатный аккаунт Cloudflare, вставьте профиль WireGuard откуда-то ещё, добавьте прокси SOCKS5 или обратный выход — для апстрима, который сам подключается к этой ноде.",
  "Paste the proxy's address before saving.": "Перед сохранением вставьте адрес прокси.",
  "Proxy address": "Адрес прокси",
  "SOCKS5 exit": "Выход SOCKS5",
  "That address doesn't speak SOCKS5.": "По этому адресу не отвечает SOCKS5.",
  "The node didn't answer the test in time — is it online?": "Нода не ответила на проверку вовремя — она в сети?",
  "none, or in the address above": "нет, или в адресе выше",
  "As your provider shows it: host:port:user:password, user:password@host:port or socks5://user:password@host:port. SOCKS5 only.": "Как показывает провайдер: хост:порт:пользователь:пароль, пользователь:пароль@хост:порт или socks5://пользователь:пароль@хост:порт. Только SOCKS5.",
  "How names and UDP work through this exit": "Как через этот выход работают имена и UDP",
  "Waiting for {node} to ask the proxy and report back — a few seconds.": "Ждём, пока {node} обратится к прокси и сообщит ответ, — несколько секунд.",
  "The proxy can't be reached from this node.": "С этой ноды прокси недоступен.",
  "The proxy didn't answer in time.": "Прокси не ответил вовремя.",
  "The proxy logged us in but couldn't reach the internet.": "Прокси впустил, но не смог выйти в интернет.",
  "The proxy refused the connection — is the port right?": "Прокси отклонил подключение — порт верный?",
  "The proxy refused the login — check the user and password.": "Прокси не принял вход — проверьте пользователя и пароль.",
  "The proxy refused this node's address. Some providers make you allow-list the server's IP: {v1}.": "Прокси отклонил адрес этой ноды. Некоторые провайдеры требуют внести IP сервера в белый список: {v1}.",
  "The proxy wants a login, and none is set.": "Прокси требует вход, а логин не задан.",
  "This is a Docker node: the SOCKS5 tunnel has no CPU cap of its own — the container's limit is its cap.": "Это нода Docker: у туннеля SOCKS5 нет своего ограничения CPU — его ограничивает лимит контейнера.",
  "This node isn't reporting, so it can't run the test.": "Эта нода не отвечает, поэтому проверку запустить нельзя.",
  "This node needs the 1.8.11 update for SOCKS5 exits.": "Для выходов SOCKS5 этой ноде нужно обновление 1.8.11.",
  "this node's public address": "публичный адрес этой ноды",
  "UDP is carried — calls and games work through this exit.": "UDP проходит — звонки и игры через этот выход работают.",
  "UDP is not carried — calls and games won't work through this exit. Other traffic is fine: QUIC falls back to TCP at once.": "UDP не проходит — звонки и игры через этот выход работать не будут. Остальной трафик в порядке: QUIC сразу переходит на TCP.",
  "UDP: not checked yet": "UDP: ещё не проверен",
  "unchanged": "без изменений",
  "{v1} is removed from this node and its tunnel to the proxy comes down. The proxy's address and password are deleted from the panel.": "{v1} удаляется с этой ноды, и его туннель к прокси отключается. Адрес и пароль прокси удаляются из панели.",
  "val|SOCKS5": "SOCKS5",
  "this is not a SOCKS5 proxy address — the panel speaks SOCKS5 only. Most providers list a SOCKS5 port beside the HTTP one (often 1080): paste that one, as host:port, host:port:user:password or socks5://user:password@host:port": "это не адрес прокси SOCKS5 — панель работает только с SOCKS5. У большинства провайдеров рядом с портом HTTP указан порт SOCKS5 (часто 1080): вставьте его, как хост:порт, хост:порт:пользователь:пароль или socks5://пользователь:пароль@хост:порт",
  "paste the proxy's address": "вставьте адрес прокси",
  "the proxy address has a space in it": "в адресе прокси есть пробел",
  "an IPv6 proxy address cannot be used — exits are IPv4": "адрес прокси IPv6 использовать нельзя — выходы работают по IPv4",
  "the proxy address must be host:port, host:port:user:password or user:password@host:port": "адрес прокси должен быть вида хост:порт, хост:порт:пользователь:пароль или пользователь:пароль@хост:порт",
  "this proxy address can be read more than one way — paste it as socks5://user:password@host:port": "этот адрес прокси читается не единственным образом — вставьте его как socks5://пользователь:пароль@хост:порт",
  "the proxy's address or user changed — type its password again": "адрес или пользователь прокси изменились — введите его пароль ещё раз",
  "the proxy login has a %-escape that is not text — write it without one": "в логине прокси есть %-экранирование, которое не является текстом, — напишите его без экранирования",
  "the proxy's port must be a number from 1 to 65535": "порт прокси должен быть числом от 1 до 65535",
  "the proxy's host is not an address or a name": "хост прокси — не адрес и не имя",
  "the proxy login is longer than SOCKS5 allows (255 characters)": "логин прокси длиннее, чем допускает SOCKS5 (255 символов)",
  "the proxy login has a control character in it": "в логине прокси есть управляющий символ",
  "the proxy has a password but no user name": "у прокси указан пароль, но нет имени пользователя",
  "paste the SOCKS5 proxy's address": "вставьте адрес прокси SOCKS5",
  "{v1}: this node cannot run a SOCKS5 exit yet — update the node to 1.8.11": "{v1}: эта нода пока не умеет выход SOCKS5 — обновите ноду до 1.8.11",
  "an exit cannot change between a SOCKS5 proxy and a tunnel — add a new exit instead": "выход нельзя превратить из прокси SOCKS5 в туннель и обратно — добавьте новый выход",
  "the node is not reporting — a test would never be collected": "нода не отвечает — проверку никто не заберёт",
  "the proxy address is incomplete": "адрес прокси неполный",
  "fetching the SOCKS5 tunnel program…": "загружается программа туннеля SOCKS5…",
  // WARP over MASQUE (1.8.12 item 17b, docs/WARP-MASQUE-PLAN.md §4.8)
  "fetching the MASQUE tunnel program…": "загружается программа туннеля MASQUE…",
  "WARP exit (MASQUE)": "Выход WARP (MASQUE)",
  "WARP+ exit (MASQUE)": "Выход WARP+ (MASQUE)",
  "Over MASQUE, on HTTP/3": "Через MASQUE, по HTTP/3",
  "Over MASQUE, on HTTP/2": "Через MASQUE, по HTTP/2",
  "This node cannot run WARP over MASQUE — it needs the 1.8.12 update, on amd64 or arm64.": "Эта нода не умеет WARP через MASQUE — нужно обновление 1.8.12 и процессор amd64 или arm64.",
  "{v1}: this node cannot run WARP over MASQUE — it needs the 1.8.12 update, on amd64 or arm64": "{v1}: эта нода не умеет WARP через MASQUE — нужно обновление 1.8.12 и процессор amd64 или arm64",
  "an exit cannot change between a pasted profile and a WARP account — add a new exit instead": "выход нельзя превратить из вставленного профиля в аккаунт WARP и обратно — добавьте новый выход",
  "The switch to MASQUE has not happened yet — this exit still runs over WireGuard: {v1}": "Переход на MASQUE ещё не состоялся — выход пока работает через WireGuard: {v1}",
  "The switch to WireGuard has not happened yet — this exit still runs over MASQUE: {v1}": "Переход на WireGuard ещё не состоялся — выход пока работает через MASQUE: {v1}",
  "This exit lands at Cloudflare's site in Russia ({v1}): sites blocked in Russia stay blocked through it. Over WireGuard, WARP lands outside Russia.": "Этот выход попадает на площадку Cloudflare в России ({v1}): сайты, заблокированные в России, через него остаются заблокированными. Через WireGuard WARP выходит за пределами России.",
  "Cloudflare's site this exit lands at": "Площадка Cloudflare, на которую попадает этот выход",
  "Switch this exit to MASQUE?": "Перевести этот выход на MASQUE?",
  "Switch this exit to WireGuard?": "Перевести этот выход на WireGuard?",
  "The Cloudflare account is kept. The tunnel restarts on the new transport.": "Аккаунт Cloudflare сохраняется. Туннель перезапускается на новом транспорте.",
  "For about 20 seconds the kill-switch holds this exit's users.": "Примерно на 20 секунд kill-switch задержит трафик пользователей этого выхода.",
  "For about 20 seconds this exit's users leave by this node's own address.": "Примерно на 20 секунд пользователи этого выхода выйдут в интернет с собственного адреса этой ноды.",
  "Switch": "Перевести",
  "{v1}, the failover node, has not reported yet — save this exit once it has (its copy must run the same kind)": "{v1}, нода-резерв, ещё не выходила на связь — сохраните этот выход, когда она появится (её копия должна работать на том же типе)",
  "The switch has not happened yet": "Переход ещё не состоялся",
  "val|MASQUE": "MASQUE",
  "val|HTTP/3": "HTTP/3",
  "val|HTTP/2": "HTTP/2",
  "Register": "Зарегистрировать",
  "Transport": "Транспорт",
  "MASQUE looks like ordinary HTTPS to a filter. Use it where WireGuard to Cloudflare is cut. It is slower (measured 0.5–0.75×). HTTP/2 is for a network that also cuts HTTP/3, and slower again.": "Для фильтра MASQUE выглядит как обычный HTTPS. Используйте его там, где WireGuard до Cloudflare режут. Он медленнее (по замерам 0,5–0,75×). HTTP/2 — для сети, которая режет и HTTP/3; он ещё медленнее.",
  "WireGuard is the fastest. If this node's network cuts WireGuard to Cloudflare, switch to MASQUE — the account is kept.": "WireGuard — самый быстрый. Если сеть этой ноды режет WireGuard до Cloudflare, переключитесь на MASQUE — аккаунт сохранится.",
  "On a Docker node its tunnel program runs without a CPU cap of its own.": "На Docker-ноде его программа туннеля работает без собственного ограничения CPU.",
  "An exit key restore could not be carried out": "Восстановление ключа выхода не удалось выполнить",
  "Add a dial-in exit": "Добавить обратный выход",
  "Dial-in exit": "Обратный выход",
  "Dial-in exit :{v1}": "Обратный выход :{v1}",
  "The router config changed — {v1}. Import it on the router again.": "Конфиг роутера изменился — {v1}. Импортируйте его на роутере заново.",
  "The router config changed — {v1}. Import this one on the router again.": "Конфиг роутера изменился — {v1}. Импортируйте на роутере этот.",
  "val|Dial-in": "Обратный",
  "For an upstream that can't be reached — a router behind NAT: it connects to this node.":
    "Для апстрима без белого адреса (роутер за NAT): он сам подключается к ноде.",
  "This node's end": "Сторона ноды",
  "Paste this node's side: [Interface] with ListenPort, one [Peer] — the router — with no Endpoint":
    "Вставьте сторону этой ноды: [Interface] с ListenPort и один [Peer] — роутер — без Endpoint",
  "This node's end of the tunnel: it listens on the ListenPort and the router dials it. The AllowedIPs of its [Peer] is ignored — everything is sent to the router. The PrivateKey line stands for this node's own key, which the panel keeps and never shows: leave it and the key is kept, replace it and the new one is used. The router has its own key — its config opens from the QR button on the exit's row.":
    "Сторона ноды в туннеле: она слушает ListenPort, роутер подключается к ней сам. AllowedIPs в [Peer] не учитывается — весь трафик уходит на роутер. Строка PrivateKey обозначает собственный ключ ноды — панель хранит его и никогда не показывает: оставьте её, и ключ сохранится; замените — будет использован новый. У роутера свой ключ — его конфиг открывается кнопкой QR в строке выхода.",
  "This docker node uses `bridge` networking — publish the exit's UDP port in the node's `docker-compose.yml` ({ports}) and `up -d`, or the router can't reach it.":
    "Эта docker-нода работает в сети `bridge` — опубликуйте UDP-порт выхода в `docker-compose.yml` ноды ({ports}) и выполните `up -d`, иначе роутер до неё не достучится.",
  "This panel does not know this kind of exit. It is kept as it is; you can switch it off or remove it.":
    "Эта панель не знает такой вид выхода. Он сохранён как есть: его можно выключить или удалить.",
  "{v1} is removed from this node and its tunnel comes down.": "{v1} будет удалён с этой ноды, туннель опустится.",
  "Latency is not measured for a dial-in exit — the router dials this node, so there is no server to ping.":
    "Для обратного выхода задержка не измеряется: роутер сам подключается к ноде, пинговать некого.",
  "This node needs the 1.8.11 update for dial-in exits.": "Для обратных выходов ноду нужно обновить до 1.8.11.",
  "Waiting for the router to connect. Check the router is on, its config imported, and UDP {v1} open on this node.":
    "Ждём подключения роутера. Проверьте, что роутер включён, конфиг на нём импортирован, а UDP {v1} на этой ноде открыт.",
  "The router is connected but passes no traffic — check NAT on the router.":
    "Роутер подключён, но трафик через него не идёт — проверьте NAT на роутере.",
  "Up on the node. The router connects from {v1}.": "Поднят на ноде. Роутер подключается с {v1}.",
  "this panel does not know exits of kind {v1}": "эта панель не знает выходы вида {v1}",
  "this node does not know this kind of exit — update the node": "эта нода не знает такой вид выхода — обновите ноду",
  "a dial-in exit's profile has exactly one [Peer] — the upstream": "в профиле обратного выхода ровно один [Peer] — апстрим",
  "the profile's ListenPort is not a usable port": "ListenPort в профиле — не пригодный порт",
  "a dial-in exit dials nothing, so it has no source address to pin — set Connect from to Auto":
    "обратный выход никуда не подключается сам, закреплять адрес-источник нечего — выберите «Подключаться с»: Авто",
  "UDP port {v1} is already used on this node by {v2}": "UDP-порт {v1} на этой ноде уже занят: {v2}",
  "the address {v1} is inside {v2} ({v3}) on this node — use another one":
    "адрес {v1} попадает в {v2} ({v3}) на этой ноде — возьмите другой",
  "two dial-in exits cannot listen on one port ({v1})": "два обратных выхода не могут слушать один порт ({v1})",
  "two dial-in exits cannot have one address ({v1})": "у двух обратных выходов не может быть одного адреса ({v1})",
  "Meanwhile the kill-switch is holding everything that uses this exit.": "Пока что kill-switch держит всё, что идёт через этот выход.",
  "Meanwhile everything that uses this exit goes out through this node's own IP.": "Пока что всё, что идёт через этот выход, уходит с собственного IP этой ноды.",
  // exit backups (1.8.12 item 18): «запасной выход» — never «резерв» (Primary/Backup deployments) nor «нода-зеркало» (failover node)
  "Meanwhile everything that uses this exit goes out through its backup, {v1}.": "Пока что всё, что идёт через этот выход, уходит через его запасной выход {v1}.",
  "Its backup exits are not carrying either.": "Его запасные выходы тоже не пропускают трафик.",
  "This exit has stopped carrying traffic, so everything that uses it goes out through its backup, {v1}. It moves back by itself once the exit works again.":
    "Этот выход перестал пропускать трафик, поэтому всё, что идёт через него, уходит через его запасной выход {v1}. Трафик сам вернётся обратно, как только выход снова заработает.",
  "(off)": "(выключен)",
  "On: if this exit stops working (and its backups too, if it has any), traffic using it is refused. Off: it falls back to this node's own address.":
    "Включено: если выход перестанет работать (и его запасные тоже, если они есть), трафик через него получит отказ. Выключено — он уйдёт своим адресом этой ноды.",
  "If this exit fails, use": "Если этот выход упадёт, использовать",
  "If that one fails too": "Если упадёт и он",
  "No backup": "Без запасного",
  "Nothing else": "Больше ничего",
  "While this exit is down, everything that uses it goes out through the first of these that works, and moves back by itself once this exit works again. If none works, the kill-switch decides.":
    "Пока этот выход не работает, всё, что идёт через него, уходит через первый из них, который работает, и само возвращается, как только этот выход снова заработает. Если не работает ни один — решает kill-switch.",
  "A backup carries everything that uses this exit while it is down. Without one, the kill-switch decides.":
    "Запасной выход берёт на себя всё, что идёт через этот выход, пока тот не работает. Без запасного решает kill-switch.",
  "This node needs the 1.8.12 update to use a backup — until then a failed exit falls back as before.":
    "Для запасных выходов этой ноде нужно обновление 1.8.12 — до тех пор упавший выход откатывается как раньше.",
  "It is also removed from the backups of: {v1}.": "Он также уберётся из запасных выходов у: {v1}.",
  "{v1}: the tunnel through {v2} has stopped carrying traffic — {v3} is going out through its backup exit {v4} meanwhile, and moves back by itself once it works again.":
    "{v1}: туннель через {v2} перестал пропускать трафик — {v3} пока уходит через его запасной выход {v4} и сам вернётся обратно, как только выход снова заработает.",
  "{v1}: the exit device {v2} is not up — {v3} is going out through its backup exit {v4} meanwhile, and moves back by itself once the device is up.":
    "{v1}: устройство выхода {v2} не поднято — {v3} пока уходит через его запасной выход {v4} и сам вернётся обратно, как только устройство поднимется.",
  "an exit's backups must be a list of exit ids": "запасные выходы должны быть списком id выходов",
  "{v1}: an exit cannot be its own backup": "{v1}: выход не может быть запасным сам для себя",
  "{v1}: the same backup is named twice": "{v1}: один и тот же запасной выход указан дважды",
  "{v1}: only exits this panel creates can back each other up — not an adopted device":
    "{v1}: подменять друг друга могут только выходы, созданные этой панелью, — не стороннее устройство",
  "Other exits": "Другие выходы",
  "the dial-in exit {v1}": "обратный выход {v1}",
  "{v1}: this dial-in exit listens on UDP {v2}, outside this node's declared firewall range ({v3}) — the router cannot connect until the range covers that port":
    "{v1}: этот обратный выход слушает UDP {v2} вне заявленного диапазона файрвола ноды ({v3}) — роутер не подключится, пока диапазон не покроет этот порт",
  // dial-in exits: Generate and the router's config (S9b)
  "Router config — {v1}": "Конфиг роутера — {v1}",
  "Shown once — the router's private key is not kept anywhere. Lost it? Regenerate the router config.":
    "Показывается один раз — приватный ключ роутера нигде не хранится. Потеряли? Пересоздайте конфиг роутера.",
  // S9c: the router's key kept with the client configs
  "Kept encrypted with your client configs — the QR button on the exit's row shows it again.":
    "Хранится зашифрованным вместе с конфигами клиентов — кнопка QR в строке выхода покажет его снова.",
  "Not kept with your client configs: {v1}.": "Не сохранён вместе с конфигами клиентов: {v1}.",
  "Unlock to keep the router config": "Откройте хранилище, чтобы сохранить конфиг роутера",
  "The router's config is kept encrypted with your client configs — only you can read it, with your encryption key. Unlock it so the exit's row can show the config again.":
    "Конфиг роутера хранится зашифрованным вместе с конфигами клиентов — прочитать его можете только вы своим ключом. Откройте ключ, чтобы строка выхода могла показать конфиг снова.",
  "the exit is created and works, but its router config is shown once only — unless you unlock the key in this tab before you reload.":
    "выход создаётся и работает, но конфиг роутера будет показан только один раз — если только вы не откроете ключ в этой вкладке до перезагрузки страницы.",
  "both sides still get new keys, but the router's new config is shown once only — unless you unlock the key in this tab before you reload.":
    "обе стороны всё равно получат новые ключи, но новый конфиг роутера будет показан только один раз — если только вы не откроете ключ в этой вкладке до перезагрузки страницы.",
  "Saved, but the panel did not return the exit — reload, and the QR button on its row shows the router config.":
    "Сохранено, но панель не вернула выход — обновите страницу, и кнопка QR в его строке покажет конфиг роутера.",
  "This node has no ingress address yet, so the Endpoint line is incomplete. Set one under Settings → Network, then open it again from the exit's row.":
    "У этой ноды пока нет входного адреса, поэтому строка Endpoint неполная. Задайте его в Настройки → Сеть и откройте конфиг снова из строки выхода.",
  "Dial-in exits' router configs are sealed to this panel's vault, so they stay here — open them here first, or regenerate one there":
    "Конфиги роутеров обратных выходов запечатаны хранилищем этой панели, поэтому остаются здесь — откройте их здесь заранее или пересоздайте там",
  "no dial-in exit with this id on this node": "на этой ноде нет обратного выхода с таким id",
  "the exit's router key has changed since this config was made": "ключ роутера этого выхода сменился после того, как был создан этот конфиг",
  "no encryption key for this node — set up config encryption first": "для этой ноды нет ключа шифрования — сначала настройте шифрование конфигов",
  "Unlock to show the router config": "Откройте хранилище, чтобы показать конфиг роутера",
  "The router's config is kept encrypted with your client configs — only you can read it, with your encryption key.":
    "Конфиг роутера хранится зашифрованным вместе с конфигами клиентов — прочитать его можете только вы своим ключом.",
  "the router config is not shown.": "конфиг роутера не будет показан.",
  "Couldn't reach the panel just now, so the router config could not be read. It has not been lost — try again in a moment.":
    "Сейчас не удалось связаться с панелью, поэтому конфиг роутера прочитать не вышло. Он не потерян — попробуйте ещё раз через минуту.",
  "No router config is kept for this exit": "Для этого выхода конфиг роутера не сохранён",
  "Keeping encrypted client configs is off, so the router's private key was shown once and not kept.":
    "Хранение зашифрованных конфигов клиентов выключено, поэтому приватный ключ роутера был показан один раз и не сохранён.",
  "It was kept under a previous encryption key, which this vault cannot open.":
    "Он сохранён под предыдущим ключом шифрования, который это хранилище открыть не может.",
  "It was made before the router's key was kept, pasted from elsewhere, or its keys changed since.":
    "Он создан до того, как ключ роутера стал сохраняться, вставлен извне, или его ключи с тех пор сменились.",
  "Router config": "Конфиг роутера",
  "the encryption key is locked": "ключ шифрования заперт",
  "couldn't store the router config": "не удалось сохранить конфиг роутера",
  "This node has no ingress address yet, so the Endpoint line is incomplete. Set one under Settings → Network, then regenerate.":
    "У этой ноды пока нет входного адреса, поэтому строка Endpoint неполная. Задайте его в Настройки → Сеть и пересоздайте конфиг.",
  "Download .conf": "Скачать .conf",
  "Router config copied": "Конфиг роутера скопирован",
  "On the router": "На роутере",
  "Import the config: Internet → Other connections → WireGuard → Import from file. Leave “Use for accessing the Internet” off — the router keeps its own internet; this tunnel only carries the node's traffic out.":
    "Импортируйте конфиг: Интернет → Другие подключения → WireGuard → Загрузить из файла. Оставьте «Использовать для выхода в интернет» выключенным — у роутера остаётся свой интернет, этот туннель только выводит трафик ноды наружу.",
  "Find its name: `show interface` on the command page (my.keenetic.net/a) lists it as WireguardN, described {v1}. Then, with your N:":
    "Найдите его имя: `show interface` на странице командной строки (my.keenetic.net/a) покажет его как WireguardN с описанием {v1}. Затем, со своим N:",
  "If this router's own internet goes through a VPN — swg or another — keep this tunnel on your provider, with a connection policy that uses only the provider's connection:":
    "Если собственный интернет роутера идёт через VPN — swg или другой — оставьте этот туннель на провайдере: политикой доступа, в которой есть только подключение провайдера:",
  "Network → Interfaces → Add new interface, protocol AmneziaWG (the amneziawg packages), then load this config into it. Leave “Route Allowed IPs” off.":
    "Network → Interfaces → Add new interface, протокол AmneziaWG (пакеты amneziawg), затем загрузите в него этот конфиг. «Route Allowed IPs» оставьте выключенным.",
  "Network → Interfaces → Add new interface, protocol WireGuard VPN, then “Load configuration…” with this config. Leave “Route Allowed IPs” off.":
    "Network → Interfaces → Add new interface, протокол WireGuard VPN, затем «Load configuration…» с этим конфигом. «Route Allowed IPs» оставьте выключенным.",
  "Firewall: put the interface in a zone that may forward to wan — wan masquerades by default, so the node's traffic leaves as the router.":
    "Firewall: поместите интерфейс в зону, которой разрешена пересылка в wan — wan по умолчанию делает маскарадинг, и трафик ноды уходит от имени роутера.",
  "If wan is not this router's default route (its own internet goes through a VPN), send traffic from `{v1}` out by wan with policy-based routing (pbr).":
    "Если wan — не основной маршрут роутера (его собственный интернет идёт через VPN), отправьте трафик от `{v1}` через wan маршрутизацией по политикам (pbr).",
  "Bring the config up: save it as `/etc/{v1}/{v2}.conf` and run `{v3} up {v2}`.":
    "Поднимите конфиг: сохраните его как `/etc/{v1}/{v2}.conf` и выполните `{v3} up {v2}`.",
  "Let the node's traffic out to the internet only, masqueraded — not into your local networks, nor to this machine itself. Set UPLINK to your internet interface:":
    "Выпустите трафик ноды только в интернет, с маскарадингом — не в ваши локальные сети и не к самой этой машине. В UPLINK укажите интерфейс интернета:",
  "If this machine's own internet goes through a VPN, send the node's address out by your internet interface with a policy rule.":
    "Если собственный интернет этой машины идёт через VPN, отправьте адрес ноды через интерфейс интернета правилом маршрутизации по источнику.",
  "The exit's row turns green about a minute after traffic starts to flow — the node waits that long before it routes back through a tunnel that failed.":
    "Строка выхода становится зелёной примерно через минуту после того, как пойдёт трафик, — столько нода ждёт, прежде чем вернуть трафик в туннель, который не работал.",
  "Traffic crosses it again — the node routes back through it within a minute.":
    "Трафик снова проходит — нода вернёт его в этот выход в течение минуты.",
  "Not kept — keeping encrypted client configs is off (Settings → Client configs). Download or copy it now; once closed, only Regenerate makes a new one.":
    "Не хранится — хранение зашифрованных конфигов клиентов выключено (Настройки → Конфиги клиентов). Скачайте или скопируйте его сейчас; после закрытия новый даст только пересоздание.",
  "Not kept yet — the encryption key is locked. Unlock it in this tab before you reload and it is kept; otherwise download or copy it now.":
    "Пока не сохранён — ключ шифрования заперт. Отоприте его в этой вкладке до перезагрузки, и конфиг сохранится; иначе скачайте или скопируйте его сейчас.",
  "Other router":
    "Другой роутер",
  "If this node itself is behind NAT, forward UDP {v1} to it.": "Если сама нода за NAT, пробросьте на неё UDP {v1}.",
  "The panel makes both sides; you import the router's config on the router.": "Панель создаст обе стороны, а конфиг роутера вы импортируете на роутере.",
  "val|WireGuard": "WireGuard",
  "AmneziaWG 2.0": "AmneziaWG 2.0",
  "The router must be able to import it — check what its firmware supports.": "Роутер должен уметь его импортировать — проверьте, что поддерживает его прошивка.",
  "Already have the router's config?": "Конфиг роутера уже есть?",
  "Paste the server config instead": "Вставьте серверный конфиг",
  "Creating…": "Создаём…",
  "Regenerate router config": "Пересоздать конфиг роутера",
  "Saved, but the panel did not return the exit — reload and regenerate.": "Сохранено, но панель не вернула выход — обновите страницу и пересоздайте конфиг.",
  "Regenerate the router config?": "Пересоздать конфиг роутера?",
  "Regenerate": "Пересоздать",
  "Both sides get new keys. The router stops connecting until it imports the new config.":
    "Обе стороны получат новые ключи. Роутер не подключится, пока не импортирует новый конфиг.",
  "port {v1} → {v2}": "порт {v1} → {v2}",
  "address {v1} → {v2}": "адрес {v1} → {v2}",
  "the AmneziaWG parameters": "параметры AmneziaWG",
  "this node's key": "ключ этой ноды",
  "the preshared key": "общий ключ (PSK)",
  "AmneziaWG 3.1: {v1}": "AmneziaWG 3.1: {v1}",
  "a dial-in exit can only be generated from the exits screen": "обратный выход можно сгенерировать только на экране выходов",
  "the generated keys are not usable keys": "сгенерированные ключи непригодны",
  "choose WireGuard, AmneziaWG 2.0 or AmneziaWG 3.1": "выберите WireGuard, AmneziaWG 2.0 или AmneziaWG 3.1",
  "no free port in 42821–42899 on this node, nor in its declared firewall range — type a port":
    "на этой ноде нет свободного порта ни в 42821–42899, ни в объявленном диапазоне брандмауэра — укажите порт",
  "the port must be a number from 1 to 65535": "порт — число от 1 до 65535",
  "the MTU must be a number from 576 to 1500": "MTU — число от 576 до 1500",
  "UDP port {v1} is in the reserved system mesh range ({v2})": "UDP-порт {v1} входит в зарезервированный диапазон системных mesh-связей ({v2})",
  "Ports 20000–29999 are kept for devices' incoming torrent ports — pick another port.": "Порты 20000–29999 отведены под входящие торрент-порты устройств — выберите другой порт.",
  "S1–S4 must be at least 12 for AmneziaWG 3.1 — header protection refuses less":
    "для AmneziaWG 3.1 S1–S4 должны быть не меньше 12 — защита заголовков не принимает меньше",
  "UDP port {v1} is outside this node's declared firewall ranges ({v2}) — the router could never reach it; pick a port inside them, or add it to udpPortRanges":
    "UDP-порт {v1} вне объявленных диапазонов брандмауэра этой ноды ({v2}) — роутер до него не достучится; выберите порт внутри них или добавьте его в udpPortRanges",
  "this exit": "этот выход",
  "Port": "Порт",
  "Parameters": "Параметры",
  "val|generated": "генерируется",
  "Blank: a free port of {v1} — on a node whose firewall is declared (NixOS), inside what it declares. Not 51820, the port every scanner tries first.":
    "Пусто — свободный порт из {v1}, а на ноде с объявленным брандмауэром (NixOS) — из того, что он открывает. Не 51820: его сканеры пробуют первым.",
  "Type - in a cell for no such line on the router either; a blank cell is drawn — the value shown in it, or a random one.":
    "Впишите - в ячейку, чтобы такой строки не было и у роутера; пустая ячейка заполняется — показанным в ней значением или случайным.",
  "Drawn for this exit; the router's config carries the same key.":
    "Генерируется для этого выхода; в конфиге роутера тот же ключ.",
  "On for every AmneziaWG 3.1 exit.": "Включено у каждого выхода AmneziaWG 3.1.",
  "~{v1} ms": "~{v1} мс",
  "Measured through the tunnel: one round trip from this node through the router to Cloudflare's nearest server. The router dials this node, so there is no server of its own to ping.":
    "Измерено через туннель: один круг от этой ноды через роутер до ближайшего сервера Cloudflare. Роутер сам подключается к ноде, поэтому своего сервера для пинга нет.",
  "The exit's server answers no ping, so this is measured through the tunnel: one round trip from this node through the exit to Cloudflare's nearest server — a little more than the exit alone.":
    "Сервер выхода не отвечает на пинг, поэтому задержка измерена через туннель: один круг от этой ноды через выход до ближайшего сервера Cloudflare — чуть больше, чем до самого выхода.",
  "S1–S4 and H1–H4 are drawn anew, and every blank cell — the router has to import its config again.":
    "S1–S4 и H1–H4 генерируются заново, как и все пустые ячейки — роутеру придётся импортировать конфиг снова.",
  "no free address pair in 10.254.0.0/16 on this node — paste a config with your own address":
    "на этой ноде нет свободной пары адресов в 10.254.0.0/16 — вставьте конфиг со своим адресом",
  "Paste the profile before saving.": "Перед сохранением вставьте профиль.",
  "Cloudflare WARP accounts, WireGuard profiles from anywhere else, and dial-in exits — an upstream such as a router behind NAT that connects to this node. Websites see the exit rather than this node.":
    "Аккаунты Cloudflare WARP, профили WireGuard откуда угодно ещё и обратные выходы — апстрим вроде роутера за NAT, который сам подключается к этой ноде. Сайты видят этот выход, а не эту ноду.",
  "WARP+ licence key — optional": "Ключ WARP+ — необязательно",
  "Paste the [Interface] / [Peer] profile here": "Вставьте сюда профиль с [Interface] / [Peer]",
  "Paste a WireGuard profile for the new exit, or remove it.":
    "Вставьте профиль WireGuard для нового exit'а или удалите его.",
  "Waiting for the node to set this up…": "Ожидание: нода ещё настраивает…",
  // A WARP exit whose node minted a new account. «Адрес, который видят сайты» is the fact an operator
  // actually notices; «ключ, который был до этого» avoids «предыдущий эскроу», which nobody says.
  "This exit registered a new account, so the address websites see may have changed. The panel still holds the key it had before.":
    "Этот выход зарегистрировал новый аккаунт, поэтому адрес, который видят сайты, мог измениться. Ключ, который был до этого, у панели сохранён.",
  "Put the old one back": "Вернуть прежний",
  // The two vault prompts for an exit restore. They share the WDTT prompt's shape (title / why / what
  // skipping costs) because it is the same act: opening ciphertext only the operator can open.
  "Unlock to put the old key back": "Разблокируйте, чтобы вернуть прежний ключ",
  "This exit's original account is escrowed under your encryption key — the panel only ever held the ciphertext, and only you can open it. Unlock it to put that account back, along with any WARP+ licence on it. Cloudflare picks the exit address, so the old one usually comes back with it.":
    "Исходный аккаунт этого выхода лежит в хранилище под вашим ключом шифрования — панель хранила только шифротекст, открыть его можете только вы. Разблокируйте, чтобы вернуть этот аккаунт вместе с лицензией WARP+, если она на нём была. Адрес выхода назначает Cloudflare, так что прежний обычно возвращается вместе с аккаунтом.",
  "nothing changes. The exit keeps the account it just registered, and the address websites see stays the new one.":
    "ничего не изменится: выход останется на только что зарегистрированном аккаунте, а сайты будут видеть новый адрес.",
  "Unlock to restore this exit's key": "Разблокируйте, чтобы восстановить ключ выхода",
  "This node has no key for this exit, and the one it had is escrowed under your encryption key — the panel only ever held the ciphertext. Unlock it to give the node its original account back instead of a new one.":
    "У ноды нет ключа для этого выхода, а прежний лежит в хранилище под вашим ключом шифрования — панель хранила только шифротекст. Разблокируйте, чтобы вернуть ноде исходный аккаунт вместо нового.",
  "nothing is restored. The node registers a new account on its next pass instead, and websites may see a different address.":
    "ничего не восстановится: нода на следующем проходе зарегистрирует новый аккаунт, и сайты могут увидеть другой адрес.",
  "Keep the new one": "Оставить новый",
  "Keeping the new account.": "Оставляем новый аккаунт.",
  // The two switches on the exits grid. «Отказ» not «блокировка» — the traffic is refused, not filtered;
  // «своим адресом» is the whole point of the off state. For Active, «аккаунт и ключи сохраняются» is the
  // fact that had to be said: this is the switch that once destroyed the account it claimed to pause.
  "Off pauses this exit — its account and keys are kept, and anything pointing at it stays pointed at it and uses the node's default meanwhile.":
    "Выключение ставит выход на паузу: аккаунт и ключи сохраняются, всё, что на него указывает, продолжает на него указывать и пока идёт через выход ноды по умолчанию.",
  // A node whose swg-noded predates the exits feature. «Слишком старая» about the software, not the box —
  // «прошивка» would be wrong for a server — and the second sentence is the whole point: the exit itself is
  // fine, so nothing here needs re-entering after the update.
  "This node's software is too old for exits. Update the node — nothing else needs changing.":
    "Версия swg-noded на этой ноде слишком старая для exit'ов. Обновите ноду — больше ничего менять не нужно.",
  // A WARP exit that never handshook. «Не ваша вина» would be too chatty; «здесь нечего исправлять» says the
  // same thing in the panel's register. «Сети, которые блокируют WARP, выглядят ровно так» keeps the hedge —
  // the panel cannot prove it is the network, only that it looks like one.
  "The tunnel is up, but Cloudflare never answered it. Nothing here is yours to correct — the keys and the endpoint are the panel's own. Networks that block WARP look exactly like this, so try a pasted profile instead, or put this exit on another node.":
    "Туннель поднят, но Cloudflare ни разу не ответил. Здесь нечего исправлять — ключи и endpoint панель выдала сама. Сети, которые блокируют WARP, выглядят ровно так: попробуйте вставить свой профиль или перенести этот выход на другую ноду.",
  "The tunnel is up, but Cloudflare never answered it. Nothing here is yours to correct — the keys and the endpoint are the panel's own. Networks that block WARP look exactly like this, so switch this exit to MASQUE (its account is kept), try a pasted profile instead, or put it on another node.":
    "Туннель поднят, но Cloudflare ни разу не ответил. Здесь нечего исправлять — ключи и endpoint панель выдала сама. Сети, которые блокируют WARP, выглядят ровно так: переведите этот выход на MASQUE (аккаунт сохранится), вставьте свой профиль или перенесите выход на другую ноду.",
  // 1.8.12 item 11: the family the tunnel dials — before the node moves it off a silent IPv6, and after
  "The tunnel is up, but Cloudflare has not answered it over IPv6. Nothing here is yours to correct — the node tries IPv4 by itself.":
    "Туннель поднят, но Cloudflare не ответил по IPv6. Здесь нечего исправлять — нода сама пробует IPv4.",
  "The tunnel is up, but Cloudflare answered it over neither IPv6 nor IPv4. Nothing here is yours to correct — the keys and the endpoint are the panel's own. Networks that block WARP look exactly like this, so try a pasted profile instead, or put this exit on another node.":
    "Туннель поднят, но Cloudflare не ответил ни по IPv6, ни по IPv4. Здесь нечего исправлять — ключи и endpoint панель выдала сама. Сети, которые блокируют WARP, выглядят ровно так: попробуйте вставить свой профиль или перенести этот выход на другую ноду.",
  "The tunnel is up, but Cloudflare answered it over neither IPv6 nor IPv4. Nothing here is yours to correct — the keys and the endpoint are the panel's own. Networks that block WARP look exactly like this, so switch this exit to MASQUE (its account is kept), try a pasted profile instead, or put it on another node.":
    "Туннель поднят, но Cloudflare не ответил ни по IPv6, ни по IPv4. Здесь нечего исправлять — ключи и endpoint панель выдала сама. Сети, которые блокируют WARP, выглядят ровно так: переведите этот выход на MASQUE (аккаунт сохранится), вставьте свой профиль или перенесите выход на другую ноду.",
  "It dials over IPv6.": "Подключается по IPv6.",
  "It got no answer over IPv6, nor over IPv4 since.": "По IPv6 ответа не было, и по IPv4 с тех пор тоже.",
  "It dials over IPv4 now: IPv6 got no answer.": "Теперь подключается по IPv4: по IPv6 ответа не было.",
  "This exit has stopped carrying traffic, so the kill-switch is holding everything that uses it. It resumes by itself once the exit works again.":
    "Этот выход перестал пропускать трафик, поэтому kill-switch удерживает всё, что через него идёт. Трафик возобновится сам, как только выход снова заработает.",
  "This exit has stopped carrying traffic, so everything that uses it is going out through this node's own IP. It moves back by itself once the exit works again.":
    "Этот выход перестал пропускать трафик, поэтому всё, что через него шло, уходит через собственный IP этой ноды. Трафик сам вернётся в выход, как только он снова заработает.",
  "Applying your changes on the node…": "Применяем изменения на ноде…",
  "external exits": "внешние exit'ы",
  "This node is sending something the panel cannot read, so it has stopped syncing: {v1}. Its devices are left exactly as they were.":
    "Нода присылает данные, которые панель не может прочитать, поэтому синхронизация остановлена: {v1}. Её устройства остались ровно такими, какими были.",
  "external exit": "внешний exit",
  "Choose a device for the new exit, or remove it.": "Выберите устройство для нового exit'а или удалите его.",
  "Active": "Активен",
  "Kill-switch": "Kill-switch",

  // ── Nodes screen: node cards, interfaces, adopt/restore, health, updates (js/screen-nodes.js) ─
  "Unknown server": "Неизвестный сервер",
  "this server isn't in the fleet.": "этого сервера нет во флоте.",
  "{ago} ago": "{ago} назад",
  "stale for {ago}": "молчит {ago}",
  "reporting": "на связи",
  "awaiting enroll": "ждёт подключения",
  "stale": "молчит",
  "Node connections": "Связи ноды",
  "Link up": "Связь есть",
  "Connecting…": "Подключение…",
  // a server being worked on (ui.js WorkLine, workTag)
  "status|Server is being updated": "Сервер обновляется",
  "its server is being worked on — the device comes back with it": "сервер обновляется или переносится, устройство вернётся вместе с ним",
  "This server is being worked on. What runs on it comes back by itself.": "На этом сервере идут работы. Всё, что на нём запущено, вернётся само.",
  "Checking that everything is back.": "Проверяем, что всё снова работает.",
  "Connections through this server may drop for a moment.": "Соединения через этот сервер могут ненадолго прерываться.",
  "Connections through these servers may drop for a moment.": "Соединения через эти серверы могут ненадолго прерываться.",
  "*{v1}* is being updated.": "*{v1}* обновляется.",
  "*{v1}* are being updated.": "*{v1}* обновляются.",
  "*{v1}* is being re-installed.": "*{v1}* переустанавливается.",
  "*{v1}* are being re-installed.": "*{v1}* переустанавливаются.",
  "*{v1}* is being installed.": "*{v1}* устанавливается.",
  "*{v1}* is moving to Docker.": "*{v1}* переносится в Docker.",
  "*{v1}* are moving to Docker.": "*{v1}* переносятся в Docker.",
  "*{v1}* is moving out of Docker.": "*{v1}* переносится из Docker.",
  "*{v1}* are moving out of Docker.": "*{v1}* переносятся из Docker.",
  "*{v1}* is being uninstalled.": "*{v1}* удаляется.",
  "*{v1}* are being uninstalled.": "*{v1}* удаляются.",
  "*{v1}* is updated.": "*{v1}* обновлён.",
  "*{v1}* are updated.": "*{v1}* обновлены.",
  "*{v1}* is re-installed.": "*{v1}* переустановлен.",
  "*{v1}* are re-installed.": "*{v1}* переустановлены.",
  "*{v1}* has moved to Docker.": "*{v1}* перенесён в Docker.",
  "*{v1}* have moved to Docker.": "*{v1}* перенесены в Docker.",
  "*{v1}* has moved out of Docker.": "*{v1}* перенесён из Docker.",
  "*{v1}* have moved out of Docker.": "*{v1}* перенесены из Docker.",
  // a server that waits for a restart (ui.js RestartLine)
  "This server must be restarted.": "Нужно перезагрузить сервер.",
  "Restart recommended.": "Рекомендуется перезагрузить сервер.",
  "A restart of the panel's server is recommended.": "Рекомендуется перезагрузить сервер панели.",
  "AmneziaWG interfaces can't come up until then: their module is ready only for the newer system kernel ({v1}).": "До этого интерфейсы AmneziaWG не поднимутся: их модуль готов только для нового ядра системы ({v1}).",
  "Until then AmneziaWG runs slower: its module is ready only for the newer system kernel ({v1}).": "До этого AmneziaWG работает медленнее: его модуль готов только для нового ядра системы ({v1}).",
  "A newer system kernel ({v1}) is installed; it takes effect after a restart.": "Установлено новое ядро системы ({v1}), оно заработает после перезагрузки.",
  "System updates take effect after a restart.": "Обновления системы заработают после перезагрузки.",
  "The panel and subscriptions are away for a minute or two.": "Панель и подписки будут недоступны минуту-две.",
  "Connections through this server and the panel drop for a minute or two.": "Соединения через этот сервер и панель прервутся на минуту-две.",
  "Connections through this server drop for a minute or two.": "Соединения через этот сервер прервутся на минуту-две.",
  "On the server {v1}, run:": "На сервере {v1} выполните:",
  "On the panel's server, run:": "На сервере панели выполните:",
  "Link down": "Связи нет",
  "Smart cascade: routes selected destinations out via {node}": "Умный каскад: выбранные направления идут через {node}",
  "smart cascade": "умный каскад",
  "Tunnel": "Туннель",
  "Carrying": "Несёт",
  "Listen": "Слушает",
  // budget-ok: Panel heading on its own line
  "User interfaces": "Интерфейсы",
  "Interfaces": "Интерфейсы",
  "Turn-proxies": "Turn-прокси",
  "Turn proxies": "Turn-прокси",
  "Setup turn-proxy": "Поднять turn-прокси",
  "Create new interface": "Создать интерфейс",
  "Adopt": "Принять",
  // budget-ok: card button, row wraps
  "Restore": "Восстановить",
  "Recreate": "Пересоздать",
  "Create": "Создать",
  "Install": "Установить",
  "Restore server identity": "Вернуть идентичность сервера",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Recreate & rekey": "Пересоздать и сменить ключи",
  // budget-ok: sheet title, 620px wide
  "Recreate & rekey · {iface}": "Пересоздать и сменить ключи · {iface}",
  // budget-ok: card button in place of Restore
  "Restoring…": "Восстанавливаю…",
  "vCPU": "vCPU",
  "Being taken over — the node applies this on its next sync": "Принимается — нода применит это на следующей синхронизации",
  "Found at": "Найден в",
  "None": "Нет",
  "Fork": "Форк",
  "value|unknown": "неизвестно",
  "Ports": "Порты",
  // budget-ok: faint value in a card row, its own cell
  "set on adopt": "задаётся при приёме",
  "taking it over…": "принимаем…",
  "the node is tearing it down…": "нода сносит его…",
  "reading server…": "читаю сервер…",
  "No managed interfaces reported.": "Управляемых интерфейсов не найдено.",
  "This node isn't sending any data right now": "Эта нода сейчас не присылает данных",
  "This node hasn't reported in yet — its interfaces will show up here once it runs the installer and syncs.":
    "Нода ещё не отчиталась — её интерфейсы появятся здесь, как только она отработает установщик и синхронизируется.",
  "Lost the enrollment token or the install command? Rotate the node's token to generate a fresh install command.":
    "Потеряли токен подключения или команду установки? Смените токен ноды, чтобы получить свежую команду.",
  "Add your first entry server — you'll get a one-time command to run on it.":
    "Добавьте первый входной сервер — вы получите одноразовую команду для запуска на нём.",
  "All servers run {daemon}, which syncs to this panel over HTTPS — the node needs no inbound access.":
    "На всех серверах работает {daemon}, который синхронизируется с этой панелью по HTTPS — входящий доступ ноде не нужен.",

  // Tooltips on the node/interface cards — hover captions, no box to overflow.
  // budget-ok: hover caption
  "Recreate this node's missing interfaces with their original identities — node-rebuild recovery":
    "Пересоздать пропавшие интерфейсы этой ноды с их прежними идентичностями — восстановление после пересборки",
  // budget-ok: hover caption
  "No turn-proxy build for this node's architecture{arch} — only amd64 and arm64 are supported.":
    "Для архитектуры этой ноды{arch} нет сборки turn-прокси — поддерживаются только amd64 и arm64.",
  "Set up the node's first turn-proxy": "Поднять первый turn-прокси на ноде",
  "Setting it up on the node": "Настраиваем на ноде",
  "Drop this pending request": "Снять этот запрос",
  "Cancel this request": "Отменить этот запрос",
  "The node tears it down on its next sync": "Нода снесёт его на следующей синхронизации",
  "The node takes it over on its next sync": "Нода примет его на следующей синхронизации",
  "Taking it over — the node applies this on its next sync": "Принимаем — нода применит это на следующей синхронизации",
  "Adopt this interface — choose its type, keys and devices are kept": "Принять интерфейс — выберите тип; ключи и устройства сохранятся",
  "Adopt this WDTT server — its key and passwords are kept": "Принять этот сервер WDTT — его ключ и пароли сохранятся",
  "On the node, not managed by the panel": "Есть на ноде, но панелью не управляется",
  "Dismissed — the panel isn't managing it": "Скрыт — панель им не управляет",
  "This interface is gone from the node": "Этот интерфейс пропал с ноды",
  "This WDTT server is gone from the node": "Этот сервер WDTT пропал с ноды",
  // budget-ok: hover caption
  "Gone with no recoverable key — recreate fresh + rekey": "Пропал, ключ не восстановить — пересоздать заново и сменить ключи",
  // budget-ok: hover caption
  "Recreate this interface with its original identity — recovers every device on it":
    "Пересоздать интерфейс с прежней идентичностью — вернёт все его устройства",
  // budget-ok: hover caption
  "Recreate this interface with a NEW key and rekey every device on it (clients re-import)":
    "Пересоздать интерфейс с НОВЫМ ключом и сменить ключи всем устройствам (клиентам нужен повторный импорт)",
  // budget-ok: hover caption
  "Confirming it's really gone (a couple of minutes) before Restore is offered":
    "Убеждаемся, что он действительно пропал (пара минут), прежде чем предлагать восстановление",
  // budget-ok: hover caption
  "Confirming it's really gone (a couple of minutes) before Recreate is offered":
    "Убеждаемся, что он действительно пропал (пара минут), прежде чем предлагать пересоздание",
  // budget-ok: hover caption on a drag grip
  "Drag to reorder": "Перетащите, чтобы изменить порядок",
  "The node is converting between bare-metal and docker": "Нода конвертируется между bare-metal и docker",
  // budget-ok: hover caption
  "Server wiped — its identity is escrowed; open to Restore or Recreate fresh":
    "Сервер стёрт — его идентичность в хранилище; откройте, чтобы восстановить или пересоздать заново",
  "Exits directly from this node": "Выходит напрямую с этой ноды",
  // budget-ok: hover caption
  "Stopped by you — open to Start it": "Остановлен вами — откройте, чтобы запустить",
  "Interface down on the node": "Интерфейс не поднят на ноде",
  // budget-ok: hover caption
  "{v1}: the exit device {v2} is down — the kill-switch is holding {v3}, so nothing is leaving. Bring {v2} up to restore it.": "{v1}: устройство выхода {v2} выключено — kill-switch удерживает {v3}, наружу ничего не уходит. Поднимите {v2}, чтобы восстановить выход.",
  "{v1}: the exit device {v2} is down — {v3} is falling back to this node's own IP instead of the exit. Bring {v2} up, or turn the exit's kill-switch on to stop the traffic instead.": "{v1}: устройство выхода {v2} выключено — {v3} уходит через собственный IP этой ноды вместо exit'а. Поднимите {v2} или включите у этого exit'а kill-switch, чтобы трафик вместо этого останавливался.",
  "{v1}: the tunnel through {v2} has stopped carrying traffic — the kill-switch is holding {v3}, so nothing is leaving. Traffic resumes by itself once the exit works again.": "{v1}: туннель через {v2} перестал пропускать трафик — kill-switch удерживает {v3}, наружу ничего не уходит. Трафик возобновится сам, как только exit снова заработает.",
  "{v1}: the tunnel through {v2} has stopped carrying traffic — {v3} is going out through this node's own IP until it works again, then moves back by itself. Turn the exit's kill-switch on to stop the traffic instead.": "{v1}: туннель через {v2} перестал пропускать трафик — {v3} уходит через собственный IP этой ноды, пока exit не заработает, а затем сам вернётся обратно. Включите у этого exit'а kill-switch, чтобы трафик вместо этого останавливался.",
  "This node is at its limit of {v1} places it can route to, so these exits never got a slot: {v2}. Their kill-switch is holding nothing — that traffic is going out directly instead of stopping. Remove an exit or a forward to free a slot.": "Нода достигла предела в {v1} направлений маршрутизации, поэтому эти exit'ы не получили слот: {v2}. Их kill-switch ничего не удерживает — трафик уходит напрямую вместо того, чтобы остановиться. Удалите exit или переброс, чтобы освободить слот.",
  "This node is at its limit of {v1} places it can route to, so these never got a slot and their traffic is going out directly: {v2}. Remove an exit or a forward to free a slot.": "Нода достигла предела в {v1} направлений маршрутизации, поэтому эти не получили слот и их трафик уходит напрямую: {v2}. Удалите exit или переброс, чтобы освободить слот.",
  "This node is at its limit of {v1} places it can route to, and {v2} of the places it sends traffic never got a slot — that traffic is going out directly. Remove an exit or a forward to free a slot.": "Нода достигла предела в {v1} направлений маршрутизации, и {v2} из направлений, куда она шлёт трафик, не получили слот — этот трафик уходит напрямую. Удалите exit или переброс, чтобы освободить слот.",
  "This node's mesh subnet {v1} is not an IPv4 range of /31 or larger, so its links to {v2} cannot be made. Fix it in this node's settings.": "Подсеть меша этой ноды {v1} не является диапазоном IPv4 размером /31 или шире, поэтому меш-линки к этим нодам не создаются: {v2}. Исправьте её в настройках ноды.",
  "The panel's mesh subnet {v1} is not an IPv4 range of /31 or larger, so this node's links to {v2} cannot be made. Fix it in Panel settings.": "Подсеть меша панели {v1} не является диапазоном IPv4 размером /31 или шире, поэтому меш-линки этой ноды к этим нодам не создаются: {v2}. Исправьте её в настройках панели.",
  "This node's mesh subnet {v1} has no free /31 left, so its links to {v2} cannot be made. Widen it in this node's settings.": "В подсети меша этой ноды {v1} не осталось свободных /31, поэтому меш-линки к этим нодам не создаются: {v2}. Расширьте её в настройках ноды.",
  "The panel's mesh subnet {v1} has no free /31 left, so this node's links to {v2} cannot be made. Widen it in Panel settings.": "В подсети меша панели {v1} не осталось свободных /31, поэтому меш-линки этой ноды к этим нодам не создаются: {v2}. Расширьте её в настройках панели.",
  "{v1}: there is no device called {v2} on this node — the kill-switch is holding {v3}, so nothing is leaving. Correct the device name on the exit to restore it.": "{v1}: на этой ноде нет устройства с именем {v2} — kill-switch удерживает {v3}, наружу ничего не уходит. Исправьте имя устройства у этого exit'а, чтобы восстановить выход.",
  "{v1}: there is no device called {v2} on this node — {v3} is falling back to this node's own IP instead of the exit. Correct the device name on the exit, or turn its kill-switch on to stop the traffic instead.": "{v1}: на этой ноде нет устройства с именем {v2} — {v3} уходит через собственный IP этой ноды вместо exit'а. Исправьте имя устройства у этого exit'а или включите у него kill-switch, чтобы трафик вместо этого останавливался.",
  "strict reverse-path filtering is still on for {v1} — replies to routed traffic are dropped, so a cascade or exit route carries packets out and nothing comes back. Set net.ipv4.conf.{v1}.rp_filter=2 on the host (a container can't set it for itself).": "строгая проверка обратного пути всё ещё включена для {v1} — ответы на маршрутизируемый трафик отбрасываются, поэтому каскад или маршрут через exit выпускает пакеты наружу, а обратно ничего не приходит. Установите net.ipv4.conf.{v1}.rp_filter=2 на хосте (контейнер не может сделать это сам).",
  "{v1}: edited directly on the server": "{v1}: изменено напрямую на сервере",
  "{v1}: the escrowed key hasn't been proved to open — unlock the vault and the panel checks it": "{v1}: депонированный ключ ещё не проверен на открытие — разблокируйте хранилище, и панель это проверит",
  "{v1}: egress IP {v2} is no longer on the node": "{v1}: исходящий IP {v2} больше не принадлежит ноде",
  "{v1}: WAN interface {v2} is no longer on the node": "{v1}: WAN-интерфейс {v2} больше не существует на ноде",
  "{v1}: interface down on the node": "{v1}: интерфейс опущен на ноде",
  "{v1}: interface down on the node (repair available)": "{v1}: интерфейс опущен на ноде (доступно исправление)",
  "{v1}: interface stopped": "{v1}: интерфейс остановлен",
  "{v1}: will not start after a reboot — update this node to repair it": "{v1}: не поднимется после перезагрузки — обновите ноду, чтобы это исправить",
  "{v1}: not running": "{v1}: не запущен",
  // «перезапусков: N» — the count after a colon, so it never has to agree with a noun (3 перезапуска / 5 перезапусков)
  "{v1}: crash-looping — {v2} restarts in {v3} min": "{v1}: падает по кругу — перезапусков за {v3} мин: {v2}",
  "{v1}: all {v3} addresses are in use — users who can't connect: {v2}": "{v1}: заняты все адреса (их {v3}) — не могут подключиться пользователей: {v2}",
  "{v1} on {v2} is full — devices: {v3} of {v4}. Put this one on another instance, or add one.": "{v1} на {v2} заполнен — устройств: {v3} из {v4}. Поставьте это устройство на другой экземпляр или добавьте новый.",
  "Full — every address this server can give is taken. Put this device on another instance, or add one.": "Заполнен — все адреса, которые может выдать этот сервер, заняты. Поставьте это устройство на другой экземпляр или добавьте новый.",
  "{v1} of {v2} addresses taken": "Занято адресов: {v1} из {v2}",
  "Full — every address this server can give is taken.": "Заполнен — все адреса, которые может выдать этот сервер, заняты.",
  "With these settings {v1} on {v2} is too small — devices: {v3}, addresses: {v4}. Move {v5} of them to another instance first.": "С этими настройками {v1} ({v2}) слишком мал — устройств: {v3}, адресов: {v4}. Сначала перенесите на другой экземпляр устройств: {v5}.",
  "the address clients dial ({v1}) is no longer on this node — new turn-proxies are created with it and will fail to start": "адрес, на который подключаются клиенты ({v1}), больше не принадлежит этой ноде — новые turn-прокси создаются с ним и не смогут запуститься",
  "the address clients dial ({v1}) is not on this node — fine behind NAT that forwards it here; otherwise clients cannot reach this node": "адрес, на который подключаются клиенты ({v1}), не принадлежит этой ноде — за NAT, который пробрасывает его сюда, это нормально; иначе клиенты не могут подключиться к этой ноде",
  "{v1} {v2} is bound to {v3}, which is no longer on this node": "{v1} {v2} привязан к {v3} — этого адреса больше нет на ноде",
  "{v1}: interface missing on the node (restore available)": "{v1}: интерфейс отсутствует на ноде (доступно восстановление)",
  "AmneziaWG kernel module not built/loaded — awg interfaces run on the slower fallback datapath; update the node to rebuild the module": "Модуль ядра AmneziaWG не собран или не загружен — awg-интерфейсы работают на более медленном резервном датапасе в пользовательском пространстве; обновите ноду, чтобы пересобрать модуль",
  "{v1}: on the slower fallback datapath — update the node to move it back to the kernel module": "{v1}: на более медленном резервном датапасе — обновите ноду, чтобы вернуть его на модуль ядра",
  "AmneziaWG runs on the slower fallback datapath — its kernel module isn’t built or loaded; running Update rebuilds it": "AmneziaWG работает на более медленном резервном датапасе — модуль ядра не собран или не загружен; «Обновить» пересоберёт его",
  "AmneziaWG kernel module not built/loaded — awg interfaces can't come up; update the node to rebuild it": "Модуль ядра AmneziaWG не собран или не загружен — awg-интерфейсы не поднимутся; обновите ноду, чтобы пересобрать его",
  "AmneziaWG: Secure Boot refuses this node's kernel module — its signing key is not enrolled, so awg interfaces run on the slower fallback datapath. Enrol the key once on the node: sudo mokutil --import {v1}, reboot, and pick “Enroll MOK” at the console": "AmneziaWG: Secure Boot не пускает модуль ядра этой ноды — его ключ подписи не зарегистрирован, поэтому awg-интерфейсы работают на более медленном резервном датапасе. Зарегистрируйте ключ один раз на ноде: sudo mokutil --import {v1}, перезагрузитесь и выберите «Enroll MOK» на консоли",
  "AmneziaWG: Secure Boot refuses this node's kernel module — its signing key is not enrolled, so awg interfaces can't come up. Enrol the key once on the node: sudo mokutil --import {v1}, reboot, and pick “Enroll MOK” at the console": "AmneziaWG: Secure Boot не пускает модуль ядра этой ноды — его ключ подписи не зарегистрирован, поэтому awg-интерфейсы не поднимутся. Зарегистрируйте ключ один раз на ноде: sudo mokutil --import {v1}, перезагрузитесь и выберите «Enroll MOK» на консоли",
  "AmneziaWG's kernel module does not compile on this node's kernel yet — awg interfaces run on the slower fallback datapath; an update tries again when a new kernel or a newer AmneziaWG build arrives": "Модуль ядра AmneziaWG пока не собирается на ядре этой ноды — awg-интерфейсы работают на более медленном резервном датапасе; обновление попробует снова, когда выйдет новое ядро или новая сборка AmneziaWG",
  "AmneziaWG's kernel module does not compile on this node's kernel yet — awg interfaces can't come up; an update tries again when a new kernel or a newer AmneziaWG build arrives": "Модуль ядра AmneziaWG пока не собирается на ядре этой ноды — awg-интерфейсы не поднимутся; обновление попробует снова, когда выйдет новое ядро или новая сборка AmneziaWG",
  "the package manager on this node has unfinished work ({v1}) — every install and update on the box fails until it is finished: run sudo dpkg --configure -a on the node, then sudo apt-get -f install if anything is left": "у менеджера пакетов на этой ноде осталась незавершённая работа ({v1}) — пока её не завершить, любая установка и обновление на сервере заканчиваются ошибкой: выполните на ноде sudo dpkg --configure -a, а если что-то осталось — sudo apt-get -f install",
  "a package manager run on this node was interrupted — every install and update on the box fails until it is finished: run sudo dpkg --configure -a on the node": "работа менеджера пакетов на этой ноде была прервана — пока её не завершить, любая установка и обновление на сервере заканчиваются ошибкой: выполните на ноде sudo dpkg --configure -a",
  "AmneziaWG runs on the slower fallback datapath — its kernel module does not compile on this kernel yet; an update tries again when a new kernel or a newer AmneziaWG build arrives": "AmneziaWG работает на более медленном резервном датапасе — модуль ядра пока не собирается на этом ядре; обновление попробует снова, когда выйдет новое ядро или новая сборка AmneziaWG",
  "the AmneziaWG kernel module does not compile on this kernel yet — awg interfaces can’t come up; an update tries again when a new kernel or a newer AmneziaWG build arrives": "модуль ядра AmneziaWG пока не собирается на этом ядре — awg-интерфейсы не поднимутся; обновление попробует снова, когда выйдет новое ядро или новая сборка AmneziaWG",
  "Secure Boot refuses the AmneziaWG kernel module — its signing key is not enrolled ({v1}). Enrol it once: sudo mokutil --import {v2}, reboot, and pick “Enroll MOK” at the console": "Secure Boot не пускает модуль ядра AmneziaWG — его ключ подписи не зарегистрирован ({v1}). Зарегистрируйте его один раз: sudo mokutil --import {v2}, перезагрузитесь и выберите «Enroll MOK» на консоли",
  "awg interfaces run on the slower fallback datapath": "awg-интерфейсы работают на более медленном резервном датапасе",
  "awg interfaces can’t come up": "awg-интерфейсы не поднимутся",
  "AmneziaWG: Secure Boot refuses this node's kernel module — its signing key is not enrolled, so awg interfaces run on the slower fallback datapath. Enrol the key DKMS signed it with once on the node — sudo mokutil --import /var/lib/shim-signed/mok/MOK.der on Ubuntu, /var/lib/dkms/mok.pub on Debian — then reboot and pick “Enroll MOK” at the console": "AmneziaWG: Secure Boot не пускает модуль ядра этой ноды — его ключ подписи не зарегистрирован, поэтому awg-интерфейсы работают на более медленном резервном датапасе. Зарегистрируйте ключ, которым DKMS подписал модуль, один раз на ноде — sudo mokutil --import /var/lib/shim-signed/mok/MOK.der в Ubuntu, /var/lib/dkms/mok.pub в Debian, — затем перезагрузитесь и выберите «Enroll MOK» на консоли",
  "AmneziaWG: Secure Boot refuses this node's kernel module — its signing key is not enrolled, so awg interfaces can't come up. Enrol the key DKMS signed it with once on the node — sudo mokutil --import /var/lib/shim-signed/mok/MOK.der on Ubuntu, /var/lib/dkms/mok.pub on Debian — then reboot and pick “Enroll MOK” at the console": "AmneziaWG: Secure Boot не пускает модуль ядра этой ноды — его ключ подписи не зарегистрирован, поэтому awg-интерфейсы не поднимутся. Зарегистрируйте ключ, которым DKMS подписал модуль, один раз на ноде — sudo mokutil --import /var/lib/shim-signed/mok/MOK.der в Ubuntu, /var/lib/dkms/mok.pub в Debian, — затем перезагрузитесь и выберите «Enroll MOK» на консоли",
  "Secure Boot refuses the AmneziaWG kernel module — its signing key is not enrolled ({v1}). Enrol the key DKMS signed it with once — sudo mokutil --import /var/lib/shim-signed/mok/MOK.der on Ubuntu, /var/lib/dkms/mok.pub on Debian — then reboot and pick “Enroll MOK” at the console": "Secure Boot не пускает модуль ядра AmneziaWG — его ключ подписи не зарегистрирован ({v1}). Зарегистрируйте ключ, которым DKMS подписал модуль, один раз — sudo mokutil --import /var/lib/shim-signed/mok/MOK.der в Ubuntu, /var/lib/dkms/mok.pub в Debian, — затем перезагрузитесь и выберите «Enroll MOK» на консоли",
  "A reboot fixes this — the kernel module is built for the newer kernel, and the reboot starts it. Until then awg interfaces stay on the userspace datapath, if it is installed.": "Это исправит перезагрузка — модуль ядра собран для более нового ядра, и перезагрузка его запустит. До тех пор awg-интерфейсы остаются на датапасе в пользовательском пространстве, если он установлен.",
  "AmneziaWG runs on the slower fallback datapath — its kernel module is ready for kernel {v1}, installed but not running yet; reboot this server to start it": "AmneziaWG работает на более медленном резервном датапасе — модуль ядра готов для ядра {v1}, которое установлено, но ещё не запущено; перезагрузите этот сервер, чтобы запустить его",
  "the AmneziaWG kernel module is ready for kernel {v1}, installed but not running yet — awg interfaces can’t come up until this server is rebooted": "модуль ядра AmneziaWG готов для ядра {v1}, которое установлено, но ещё не запущено — awg-интерфейсы не поднимутся, пока этот сервер не будет перезагружен",
  "AmneziaWG: the kernel module is ready for kernel {v1}, installed but not running yet — awg interfaces run on the slower fallback datapath until the node is rebooted": "AmneziaWG: модуль ядра готов для ядра {v1}, которое установлено, но ещё не запущено — awg-интерфейсы работают на более медленном резервном датапасе, пока нода не будет перезагружена",
  "AmneziaWG: the kernel module is ready for kernel {v1}, installed but not running yet — awg interfaces can't come up until the node is rebooted": "AmneziaWG: модуль ядра готов для ядра {v1}, которое установлено, но ещё не запущено — awg-интерфейсы не поднимутся, пока нода не будет перезагружена",
  "An update cannot fix this — the key has to be enrolled once at the box's console, after a reboot. Until then awg interfaces stay on the userspace datapath, if it is installed.": "Обновление этого не исправит — ключ нужно один раз зарегистрировать в консоли сервера после перезагрузки. До тех пор awg-интерфейсы остаются на датапасе в пользовательском пространстве, если он установлен.",
  "IP forwarding is off on this node — devices connect but nothing they send can leave it. Set net.ipv4.ip_forward=1 on the host (a container can't set it for itself).":
    "На этой ноде выключена IP-маршрутизация — устройства подключаются, но отправленный ими трафик не может уйти с сервера. Установите net.ipv4.ip_forward=1 на хосте (контейнер не может сделать это сам).",
  "{v1}: this mesh link listens on UDP {v2}, outside this node's declared firewall range ({v3}) — other nodes cannot open the link to this one; it only comes up while this node dials out. Add the mesh port band to the range": "{v1}: меш-линк слушает UDP {v2} вне объявленного диапазона фаервола этой ноды ({v3}) — другие ноды не могут открыть линк к ней, он поднимается, только пока эта нода подключается сама. Добавьте в диапазон порты меш-линков",
  "{v1}: listens on UDP {v2}, outside this node's declared firewall range ({v3}) — clients cannot reach it until the range covers that port, or the interface moves inside it": "{v1}: слушает UDP {v2} вне объявленного диапазона фаервола этой ноды ({v3}) — клиенты не смогут подключиться, пока диапазон не покроет этот порт или интерфейс не переедет внутрь него",
  "A setting was edited directly on the server — open to Adopt or Restore":
    "Настройку правили прямо на сервере — откройте, чтобы принять или вернуть",

  // The "this interface is gone" explanations. The verdict is coloured, so it rides in as {verdict}.
  "The node no longer reports interface {iface} (subnet {subnet}). {verdict}, so Restore recreates it cleanly — no client changes.":
    "Нода больше не сообщает об интерфейсе {iface} (подсеть {subnet}). {verdict}, поэтому восстановление пересоздаст его чисто — у клиентов ничего не меняется.",
  "The node no longer reports interface {iface} (subnet {subnet}). {verdict}, so Restore recreates it with a new key — clients re-import.":
    "Нода больше не сообщает об интерфейсе {iface} (подсеть {subnet}). {verdict}, поэтому восстановление пересоздаст его с новым ключом — клиентам нужен повторный импорт.",
  "Its original server key is recoverable": "Исходный ключ сервера восстановим",
  "Its original server key can't be recovered": "Исходный ключ сервера восстановить нельзя",
  "The node no longer reports {iface}, and {verdict} — there's nothing to restore. Recreate it with a new key; {count} get fresh configs to re-import.":
    "Нода больше не сообщает об {iface}, и {verdict} — восстанавливать нечего. Пересоздайте его с новым ключом; каждому клиенту нужно будет заново импортировать конфиг — это {count}.",
  "its server key can't be recovered": "ключ его сервера восстановить нельзя",
  "The node no longer reports WDTT server {iface} (subnet {subnet}). {verdict}, so Restore brings it back unchanged — no user re-imports.":
    "Нода больше не сообщает о сервере WDTT {iface} (подсеть {subnet}). {verdict}, поэтому восстановление вернёт его без изменений — пользователям не нужен повторный импорт.",
  "Its identity is escrowed in your Encryption Vault": "Его идентичность депонирована в хранилище шифрования",
  "The node no longer reports WDTT server {iface} (subnet {subnet}). {verdict}, so it can only come back with a new key — every user re-imports.":
    "Нода больше не сообщает о сервере WDTT {iface} (подсеть {subnet}). {verdict}, поэтому вернуть его можно только с новым ключом — импорт понадобится всем пользователям.",
  "No escrowed identity is stored": "Депонированной идентичности нет",

  // Health card
  "Health": "Состояние",
  "CPU": "CPU",
  "CPU load": "Нагрузка CPU",
  "CPU history": "История CPU",
  "Memory": "Память",
  "Disk": "Диск",
  "No health data reported yet.": "Данных о состоянии пока нет.",

  // Updates
  "Update available": "Есть обновление",
  "Update available — open the node to update": "Есть обновление — откройте ноду, чтобы обновить",
  "Update available — v{ver}": "Есть обновление — v{ver}",
  "Update this master (panel + co-located node) to the latest release":
    "Обновить этот мастер (панель + локальная нода) до последнего релиза",
  "Update this node": "Обновить эту ноду",
  "update node to": "обновить ноду до",
  "This master is on the latest version": "На этом мастере последняя версия",
  "This node is on the latest version": "На этой ноде последняя версия",
  "A container or the datapath isn't running on this node — recreating it should fix it. ":
    "На этой ноде не работает контейнер или датапас — пересоздание должно помочь. ",
  "AmneziaWG on this node is running on the slower fallback datapath — its kernel module isn't loaded, or its interfaces haven't moved back to it yet. ": "AmneziaWG на этой ноде работает на более медленном резервном датапасе — модуль ядра не загружен или интерфейсы ещё не вернулись на него. ",
  "The AmneziaWG kernel module isn't built or loaded on this node — awg interfaces can't come up. ":
    "На этой ноде не собран или не загружен модуль ядра AmneziaWG — интерфейсы awg не поднимутся. ",
  // budget-ok: hover caption fragment, wraps
  "Re-run the updater to repair.": "Запустите обновление ещё раз, чтобы починить.",
  // budget-ok: hover caption fragment, wraps
  "Update this node to repair.": "Обновите эту ноду, чтобы починить.",
  "repair node": "починить ноду",
  // budget-ok: hover caption
  "Rotate token (re-enroll / re-install)": "Сменить токен (переподключение / переустановка)",
  // budget-ok: hover caption
  "Panel updated": "Панель обновлена",
  "Reload now": "Перезагрузить",
  "The panel was updated from {from} to {to}.": "Панель обновлена с {from} до {to}.",
  "To be sure every change takes effect, give the panel a hard reload — it drops the cached app so the new version loads cleanly.":
    "Чтобы все изменения точно применились, сделайте жёсткую перезагрузку — она сбросит кэш приложения и загрузит новую версию начисто.",
  "Press": "Нажмите",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Update now": "Обновить сейчас",
  "Update {name}": "Обновление {name}",
  "node's": "ноды",
  "panel's": "панели",
  // budget-ok: confirm sheet title
  "Update this server": "Обновление этого сервера",
  "For a {what} — including third-party components (docker / wg-awg / turn-proxies) — run this on the {side} box:":
    "Для {what} — включая сторонние компоненты (docker / wg-awg / turn-прокси) — выполните это на сервере {side}:",
  // budget-ok: bold run inside wrapping prose
  "full, controlled update": "полного управляемого обновления",
  "For an {what}, press {press} below. This also {repairs} the {side} box — reinstalls anything missing, re-enables services, and rebuilds the datapath (e.g. the AmneziaWG kernel module) — so it's worth running even when you're already up to date.":
    "Для {what} нажмите {press} ниже. Это также {repairs} сервер {side} — доустановит недостающее, включит службы и пересоберёт датапас (например, модуль ядра AmneziaWG) — так что запускать стоит, даже когда версия уже последняя.",
  // budget-ok: bold run inside wrapping prose
  "automatic update of SWG components only": "автоматического обновления только компонентов SWG",
  "repairs": "чинит",
  // ── the declarative pair: this host's installation comes from its configuration (NixOS) ──
  "This box's installation comes from its {what}, so an update is a rebuild of it — do that on the {side} box, however that configuration is applied.":
    "Установка этого сервера берётся из {what}, поэтому обновление — это его пересборка. Сделайте это на сервере {side} — тем способом, которым применяется эта конфигурация.",
  "This node can't be updated from the panel — run the command shown in the dialog on the box.":
    "Эту ноду нельзя обновить из панели — выполните на сервере команду из диалога.",
  "This box's installation comes from its {what}, so an update is a rebuild of it — run this on the {side} box:":
    "Установка этого сервера берётся из {what}, поэтому обновление — это его пересборка. Выполните это на сервере {side}:",
  // budget-ok: bold run inside wrapping prose
  "own configuration": "собственной конфигурации",
  "There is no rebuild wired to this button on this host, so it can't start one — that is deliberate: a button that reported success and changed nothing would be worse. Set the module's *selfUpdate* option to wire it, or run the command above.":
    "К этой кнопке на этом хосте не подключена пересборка, поэтому запустить её она не может — и это намеренно: кнопка, которая отчиталась об успехе и ничего не изменила, была бы хуже. Включите в модуле опцию *selfUpdate*, чтобы подключить её, или выполните команду выше.",
  "*Update now* asks this host to rebuild itself from that configuration. What it lands on is whatever the configuration's lock pins, so refresh the swg input first if you want a newer version — and the rebuild's own errors come back here if it fails.":
    "*Обновить сейчас* просит хост пересобрать себя из этой конфигурации. Соберётся то, что зафиксировано в её lock-файле, поэтому сначала обновите input swg, если нужна более новая версия, — а ошибки самой пересборки вернутся сюда, если она не удастся.",
  // budget-ok: toast, wraps
  "Update requested — applies on the node's next sync.": "Обновление запрошено — применится на следующей синхронизации ноды.",
  "{v1} skipped — turn-proxy management is off there, or their architecture has no published build.":
    "{v1} пропущено — там выключено управление turn-прокси, либо для их архитектуры нет опубликованной сборки.",
  "Automatic update isn't wired on this install — run the command shown in the dialog on the host.":
    "Автообновление на этой установке не подключено — выполните на хосте команду из диалога.",
  "Update started — the panel will restart shortly.": "Обновление запущено — панель скоро перезапустится.",
  "Update started — the panel will restart shortly. The nodes ({v1}) follow on their next sync.": "Обновление запущено — панель скоро перезапустится. Ноды ({v1}) подтянутся при следующей синхронизации.",
  "Couldn't reach the repo to check for updates.": "Не удалось достучаться до репозитория за обновлениями.",
  // Why the repo could not be reached. The stem is repeated in every one of these rather than glued to a
  // translated fragment: {v1} and the cause sit in a different order in Russian, and a translator needs the
  // whole sentence to move them. «Достучаться» matches the generic line above, which operators already know.
  "Couldn't reach {v1} to check for updates — its name could not be resolved.":
    "Не удалось достучаться до {v1} за обновлениями — имя не резолвится.",
  "Couldn't reach {v1} to check for updates — the connection was refused.":
    "Не удалось достучаться до {v1} за обновлениями — соединение отклонено.",
  "Couldn't reach {v1} to check for updates — the connection was reset.":
    "Не удалось достучаться до {v1} за обновлениями — соединение сброшено.",
  "Couldn't reach {v1} to check for updates — there is no route to it from this server.":
    "Не удалось достучаться до {v1} за обновлениями — с этого сервера до него нет маршрута.",
  "Couldn't reach {v1} to check for updates — it did not answer in time.":
    "Не удалось достучаться до {v1} за обновлениями — он не ответил вовремя.",
  // budget-ok: toast, wraps
  "Couldn't reach {v1} to check for updates — its TLS certificate could not be verified. The CA certificates on this server may be missing or out of date.":
    "Не удалось достучаться до {v1} за обновлениями — не удалось проверить его TLS-сертификат. Возможно, на этом сервере нет корневых сертификатов или они устарели.",
  "Couldn't reach {v1} to check for updates — the TLS connection failed.":
    "Не удалось достучаться до {v1} за обновлениями — не удалось установить TLS-соединение.",
  "Couldn't reach {v1} to check for updates — {v2}.":
    "Не удалось достучаться до {v1} за обновлениями — {v2}.",
  "{v1} is rate-limiting this server's address — try the check again in a few minutes.":
    "{v1} ограничивает запросы с адреса этого сервера — повторите проверку через несколько минут.",
  "{v1} answered {v2} to the update check.": "{v1} ответил {v2} на проверку обновлений.",
  "{v1} answered, but not with a version.": "{v1} ответил, но не версией.",
  "Loading changelog…": "Загружаю изменения…",
  "No changelog available.": "Список изменений недоступен.",
  // budget-ok: hover-bubble footer, wraps
  "Click to review & run the repair.": "Нажмите, чтобы посмотреть и запустить починку.",

  // ── create/edit sheets: peers, targets, nodes (js/sheets-crud.js) ──────────────────────────────
  "Create device": "Создать устройство",
  "Create node": "Создать ноду",
  "Create only": "Только создать",
  "Rotate": "Сменить",
  "Rotate link": "Сменить ссылку",
  "Rotate keys": "Сменить ключи",
  "Rotating link…": "Меняю ссылку…",
  "Rotating keys…": "Меняю ключи…",
  "Rotate subscription link": "Сменить ссылку подписки",
  "Disable": "Отключить",
  "Disable subscription": "Отключить подписку",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Reassign": "Переназначить",
  // budget-ok: confirm sheet title, 620px wide
  "Reassign device": "Переназначить устройство",
  "Log out": "Выйти",
  "Are you sure you want to logout?": "Точно выйти?",
  // budget-ok: confirm sheet title, 480px wide
  "Unlock to publish this config": "Откройте хранилище, чтобы опубликовать конфиг",
  // budget-ok: confirm sheet title, 480px wide
  "Unlock to update this subscription": "Откройте хранилище, чтобы обновить подписку",
  "Their devices are revoked and become unassigned.": "Их устройства отзываются и остаются без пользователя.",
  "Create a shareable link to this user's QR codes. New devices appear on it automatically; the unlock secret rides in the link and never reaches the server.":
    "Создать ссылку на QR этого пользователя, которой можно поделиться. Новые устройства появляются на ней сами; секрет для расшифровки едет в самой ссылке и никогда не попадает на сервер.",
  "A fresh access password is generated. The current WDTT link stops working — send the user their new link (from the subscription page) to re-import.":
    "Выпускается новый пароль доступа. Текущая ссылка WDTT перестанет работать — отправьте пользователю новую (со страницы подписки) для повторного импорта.",
  "A fresh keypair and preshared key are generated. The current config stops working — you'll need to send out the fresh QR / config to re-import. Useful if a config may have leaked.":
    "Выпускаются новая пара ключей и preshared-ключ. Текущий конфиг перестанет работать — придётся разослать свежий QR или конфиг для повторного импорта. Полезно, если конфиг мог утечь.",
  "Custom IP / Host…": "Свой IP / хост…",
  "Use custom…": "Задать своё…",

  // ── exit-device picker (plan §11.3/§11.4). Only `bad` warns; the rest say nothing or add a caveat.
  "An interface can't exit through itself.": "Интерфейс не может выходить сам через себя.",
  "That's a mesh link — send traffic there with “Forward to node”, which sets up the return path too.":
    "Это меш-линк — отправьте туда трафик через «Переслать на ноду», там заодно настраивается обратный путь.",
  "That's an interface this node serves clients on, not a way out of it.":
    "Это интерфейс, на котором нода обслуживает клиентов, а не выход из неё.",
  "That's a server device clients arrive on, not a way out.":
    "Это устройство сервера, куда приходят клиенты, а не выход.",
  "Loopback isn't a way out of this node.": "Loopback — не выход из этой ноды.",
  "This node doesn't report a device by that name.": "Нода не сообщает об устройстве с таким именем.",
  "val|No device reported": "устройств не найдено",
  "val|Choose a device…": "выберите устройство…",
  "Device name — e.g. wgcf": "Имя устройства — например, wgcf",
  "This device exists but is down right now — traffic will fall through until it comes back.":
    "Устройство есть, но сейчас не поднято — пока оно не вернётся, трафик пойдёт обычным путём.",
  "This device isn't set to come back after a reboot.":
    "Устройство не настроено на автозапуск после перезагрузки.",
  "Subscription certificate": "Сертификат подписки",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Add devices ▸": "Добавить устройства ▸",
  "Alex": "Алексей",
  "Friend": "Друг",
  // budget-ok: <label> followed by a grow spacer
  "This user’s devices": "Устройства этого пользователя",
  "Create new device": "Создать новое устройство",
  "Backup": "Резерв",
  "Add or edit connections": "Добавить или изменить подключения",
  "Turn-proxies on this interface": "Turn-прокси на этом интерфейсе",
  "No interfaces available — is a node online?": "Нет доступных интерфейсов — есть ли онлайн-нода?",
  "WDTT assigns the address on connect": "WDTT выдаёт адрес при подключении",
  "Client allowed IPs (routing)": "AllowedIPs клиента (маршрутизация)",
  "Persistent keepalive (s)": "Keepalive (с)",
  "0 disables · blank = 25.": "0 отключает · пусто = 25.",
  // budget-ok: label suffix, wraps with the label
  "— optional, to tell devices apart": "— необязательно, чтобы различать устройства",
  "iPhone, Router, Laptop…": "iPhone, роутер, ноутбук…",
  "— one, or several for redundancy (same credential)": "— одно или несколько для резерва (тот же ключ)",
  "— check to connect, uncheck to remove": "— отметить = подключить, снять = убрать",
  // A peer holding several kinds holds several independent credentials — rotating it rotates all of them.
  "Rotate credentials": "Сменить данные",
  "Rotating credentials…": "Меняем данные…",
  "This device holds several credentials — a WireGuard keypair and an access password per turn server. All of them are replaced: every config, QR and link this device already handed out stops working and must be re-imported.":
    "У этого устройства несколько учётных данных — пара ключей WireGuard и по паролю доступа на каждый turn-сервер. Заменяются все: каждый выданный конфиг, QR и ссылка перестанут работать, их нужно переимпортировать.",
  "Credentials rotated — send the user their new QR and links; the old ones no longer work.":
    "Данные сменены — отправьте пользователю новый QR и ссылки; старые больше не работают.",
  "Connections updated.": "Подключения обновлены.",
  "Delete this device?": "Удалить это устройство?",
  "Yes, delete": "Да, удалить",
  "Device deleted.": "Устройство удалено.",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Save changes": "Сохранить изменения",
  "This can't be undone.": "Отменить это нельзя.",
  "Remove this record — *{v1}{v2}*? This can't be undone.": "Удалить запись — *{v1}{v2}*? Отменить это нельзя.",
  "Delete *all {v1}* from the activity log? This can't be undone.": "Удалить из журнала *все {v1}*? Отменить это нельзя.",
  "loading config…": "загружаю конфиг…",
  "sheet|Device": "Устройство",
  "Device not found": "Устройство не найдено",
  "It may have been removed.": "Возможно, его удалили.",
  "Edit": "Изменить",
  // budget-ok: disabled-button tooltip, no box
  "Fix or remove the problem interface first — see the note above":
    "Сначала исправьте или уберите проблемный интерфейс — см. заметку выше",
  "Recreate & rekey interface": "Пересоздать и сменить ключи",
  // budget-ok: button tooltip, no box
  "Recreate this interface with a NEW key and rekey every device on it — clients re-import":
    "Пересоздать интерфейс с НОВЫМ ключом и сменить ключи всем его устройствам — клиентам нужен повторный импорт",
  // budget-ok: button tooltip, no box
  "Recreate this missing interface with its original identity — recovers every device on it":
    "Пересоздать пропавший интерфейс с прежней идентичностью — вернёт все его устройства",
  // budget-ok: button tooltip, no box
  "Assign the next free in-subnet address ({ip} is out of range)":
    "Выдать следующий свободный адрес в подсети ({ip} вне диапазона)",
  "col|Interface": "Интерфейс",
  "Editing is off while a connection sits on a missing or misconfigured interface. A device edit (keys, AmneziaWG params, DNS, address) applies to every connection, so it would leave this device inconsistent. To edit it, either Restore / Fix the interface above, or open Connections and remove that interface from this device.":
    "Редактирование выключено, пока подключение сидит на пропавшем или неверно настроенном интерфейсе. Правка устройства (ключи, параметры AmneziaWG, DNS, адрес) применяется ко всем подключениям и оставила бы устройство несогласованным. Чтобы изменить его, восстановите или исправьте интерфейс выше либо откройте «Подключения» и уберите этот интерфейс у устройства.",
  // budget-ok: label suffix, wraps with the label
  "— optional": "— необязательно",
  // budget-ok: input placeholder in a 620px sheet
  "e.g. iPhone, Work laptop": "например iPhone, рабочий ноутбук",
  "— this device only; blank = {fallback}": "— только это устройство; пусто = {fallback}",
  "follows the subscription": "как у подписки",
  "never": "никогда",
  // ONE list for every kind — a peer may hold wg/awg + WDTT + csqtt at once, so the old pair of
  // mutually-exclusive "Servers" / "Addresses" lists (and their per-kind hints) is gone.
  "label|Connections": "Подключения",

  // Naming a NEW self-contained turn instance. Creation used to demand wdtt<N> / csqtt<N>; the operator
  // picks the name now, so these are the checks that pattern was standing in for.
  "Name: letters, digits, - and _ (max 15, starting with a letter or digit).":
    "Имя: буквы, цифры, - и _ (не больше 15, начинается с буквы или цифры).",
  "Names starting with swg_ are reserved for system mesh links.":
    "Имена, начинающиеся с swg_, зарезервированы за служебными связями сети.",
  "{v1} is already a {v2} instance on this node.": "{v1} на этой ноде уже занят экземпляром {v2}.",
  "{v1} is already a WireGuard interface on this node.": "{v1} на этой ноде уже занят интерфейсом WireGuard.",
  "Changing an address moves the device on that interface.":
    "Смена адреса переносит устройство на этом интерфейсе.",
  "Changing an address moves the device on that interface. The gear holds that connection's DNS, MTU and routing.":
    "Смена адреса переносит устройство на этом интерфейсе. За шестерёнкой — DNS, MTU и маршрутизация этого подключения.",
  "These servers assign each address on connect; the user's link per server is on their subscription. There's no client config (key/DNS/MTU) — the server owns the datapath.":
    "Эти серверы выдают адрес при подключении; ссылка на каждый сервер — на подписке пользователя. Клиентского конфига (ключ/DNS/MTU) нет — датапас у сервера.",

  // Per-deployment settings (the gear on a wg/awg row) — see TargetSettingsSheet.
  "Settings — {v1}": "Настройки — {v1}",
  "These apply to this connection only — {v1} on {v2}. The device's other connections keep their own.":
    "Действуют только на это подключение — {v1} на {v2}. У остальных подключений устройства свои.",
  "Reset to interface defaults": "Сбросить к настройкам интерфейса",
  "Apply": "Применить",
  "Settings for this connection (customised)": "Настройки этого подключения (изменены)",
  "Settings for this connection (DNS, MTU, routing)": "Настройки этого подключения (DNS, MTU, маршруты)",
  "Use the gear on a row for that connection's DNS, MTU and routing.":
    "Шестерёнка в строке — DNS, MTU и маршрутизация этого подключения.",
  "AmneziaWG obfuscation parameters come from the interface itself and are the same for every client on it — change them in the interface's settings.":
    "Параметры обфускации AmneziaWG задаются самим интерфейсом и одинаковы для всех его клиентов — меняйте их в настройках интерфейса.",
  "This is a plain WireGuard interface, so it carries no AmneziaWG obfuscation parameters.":
    "Это обычный интерфейс WireGuard, параметров обфускации AmneziaWG у него нет.",
  // "iface: message" — prefixes a field error with the deployment it belongs to.
  "{v1}: {v2}": "{v1}: {v2}",

  // Node create / recover / remove
  "Node colour": "Цвет ноды",
  "Done": "Готово",
  // budget-ok: bold lead-in inside a notice, wraps
  "Shown once.": "Показывается один раз.",
  "This token authenticates the node to the panel — copy it now. You can rotate it later if it leaks.":
    "Этот токен подтверждает ноду перед панелью — скопируйте его сейчас. Позже его можно сменить, если он утечёт.",
  "Pick the one this node runs. Each fetches the installer and prompts for the endpoint.":
    "Выберите то, на чём работает эта нода. Каждая команда скачает установщик и спросит эндпоинт.",
  "① Save the enrolment token on the node":
    "① Сохраните токен подключения на ноде",
  "② Create /etc/nixos/flake.nix":
    "② Создайте /etc/nixos/flake.nix",
  "③ Build, switch, then reboot for the kernel datapath":
    "③ Соберите, переключитесь и перезагрузитесь ради ядерного датапата",
  "③ Build and switch":
    "③ Соберите и переключитесь",
  "Bare-metal (kernel)":
    "Bare-metal (ядро)",
  "Podman (container)":
    "Подман (контейнер)",
  "Runs the published image via podman (nixpkgs flags the docker package insecure; podman is not), no reboot. Replace the endpoint with this server's public IP — the panel's Update button then works with nothing else to set.":
    "Запускает опубликованный образ через podman (nixpkgs помечает пакет docker небезопасным, podman — нет), без перезагрузки. Замените endpoint на публичный IP этого сервера — кнопка «Обновить» в панели затем работает без дополнительной настройки.",
  "① Replace the token file on the node":
    "① Замените файл токена на ноде",
  "② Rebuild to pick it up":
    "② Пересоберите, чтобы применить",
  "This node's configuration already declares it — the two steps above just refresh the token and rebuild.":
    "Конфигурация этой ноды уже её объявляет — два шага выше лишь обновляют токен и пересобирают.",
  "Fresh box shown; if you already use a flake, add the swg-panel input and the services.swg-node block to yours instead. Replace the endpoint with this server's public IP — the panel's Update button then works with nothing else to set.":
    "Показан свежий сервер; если у вас уже есть flake, добавьте вход swg-panel и блок services.swg-node в него. Замените endpoint на публичный IP этого сервера — кнопка «Обновить» в панели затем работает без дополнительной настройки.",
  "Standard":
    "Обычный",
  "Declarative (NixOS)":
    "Декларативно (NixOS)",
  "Enrollment token": "Токен подключения",
  // budget-ok: toast, wraps
  "Copied": "Скопировано",
      "Run on the node —": "Выполните на ноде —",
    "This recovers {name} as {method} — the method it was already running, so its turn-proxies and interfaces are kept. To switch methods, convert the node instead.":
    "Восстановит {name} как {method} — тем же способом, которым нода уже работала, так что её turn-прокси и интерфейсы сохранятся. Чтобы сменить способ, конвертируйте ноду.",
  "Re-provision this node's mesh links?": "Перевыпустить меш-линки этой ноды?",
  "Re-provision": "Перевыпустить",
  "Rotate key": "Сменить ключ",
  // budget-ok: button tooltip, no box
  "Rotate this node's enrollment token (re-enroll / re-install)":
    "Сменить токен подключения этой ноды (переподключение / переустановка)",
  // budget-ok: section label on its own line
  "Egress": "Исходящий трафик",
  // budget-ok: field <label> on its own line
  "Default egress IP": "IP по умолчанию для выхода",
  "— direct internet exit": "— прямой выход в интернет",
  "The fallback source IP this node SNATs to when traffic exits to the internet here — applied to any interface (and traffic received from other nodes) that doesn't set its own egress IP. Interfaces with their own egress IP, and cascading traffic that exits elsewhere, are unaffected.":
    "С этого IP нода выходит в интернет по умолчанию. Он применяется там, где свой IP выхода не задан — к любому интерфейсу этой ноды и к трафику, пришедшему с других нод. Если у интерфейса задан свой IP выхода, используется он. Трафик, который уходит в интернет через другую ноду, это не затрагивает.",
  "Panel egress connection IP": "IP для связи с панелью",
  "— source to reach the panel": "— источник для доступа к панели",
  "Not an address of this node, and this node's version binds it as typed, so the server would fail with `bind: cannot assign requested address`. Update the node, or enter one of its own addresses.":
    "Это не адрес этой ноды, а её версия привязывается к адресу как есть, поэтому сервер упадёт с `bind: cannot assign requested address`. Обновите ноду или укажите один из её собственных адресов.",
  "This server still binds the address as typed — it was set up before this node could listen on all addresses — so it cannot start. *Restart service* to apply it.":
    "Этот сервер всё ещё привязывается к адресу как есть — его настроили раньше, чем нода научилась слушать на всех адресах, — поэтому он не может запуститься. Нажмите *Перезапустить*, чтобы применить.",
  "This node has several IPv4 addresses. Listening on all of them, a reply can leave from one clients didn't dial, and the VK relay drops it. Pick the address to listen on under *Listen on* — behind NAT, the one your router forwards this port to.":
    "У этой ноды несколько IPv4-адресов. Когда сервер слушает на всех, ответ может уйти с адреса, к которому клиенты не подключались, и реле VK его отбросит. Выберите адрес в поле *Слушать на* — за NAT тот, на который роутер пробрасывает этот порт.",
  "Listen on": "Слушать на",
  "Listen on must be an IPv4 address of this node, or Auto": "«Слушать на» — IPv4-адрес этой ноды или «Авто»",
  "private": "частный",
  "not on this node": "нет на этой ноде",
  "Only this address — replies leave from it. Clients still dial the endpoint above.":
    "Только этот адрес — ответы уходят с него. Клиенты по-прежнему подключаются к эндпоинту выше.",
  "The endpoint's own address when it is on this node, otherwise all addresses.":
    "Адрес эндпоинта, если он есть на этой ноде, иначе все адреса.",
  "Transfer token": "Токен переноса",
  "— to move an existing node here": "— чтобы перенести сюда ноду",
  "Carries this panel's address and this token together. On the panel that has the node now: its Transfer window, and paste this — nothing is installed.": "Содержит адрес этой панели и этот токен вместе. На панели, где сейчас нода, нажмите у неё «Передать» и вставьте это — ничего не устанавливается.",
  "The other panel's transfer token": "Токен переноса другой панели",
  "On the other panel: Nodes → Add node, then copy its Transfer token — it carries that panel's address and the new node's key together. An enrolment command still works if you have one; nothing is ever run.": "На другой панели: «Ноды» → «Добавить ноду», затем скопируйте её токен переноса — он содержит адрес той панели и ключ новой ноды. Команда установки тоже подойдёт, если она у вас есть; ничего не запускается.",
  "Escrowed server keys — re-sealed to the other panel's vault, not carried": "Депонированные ключи серверов — перезапечатываются в хранилище другой панели, а не переносятся",
  "Some of these users' devices also have connections on other nodes here — only this node moves, so those connections stay":
    "У некоторых устройств этих пользователей есть подключения и на других нодах этой панели — переносится только эта нода, те подключения остаются",
  "Worth knowing before you do this": "Что стоит знать перед переносом",
  "Nothing here disconnects anybody — every device keeps working. It is what the other panel will not know about, so you know where to look afterwards.":
    "Ничто из этого никого не отключает — все устройства продолжают работать. Это то, о чём не будет знать другая панель, чтобы вы знали, где искать потом.",
  "Hostnames for this node": "Имена (hostnames) этой ноды",
  "— offered wherever a host is asked for": "— предлагаются везде, где нужен хост",
  "Add a name": "Добавить имя",
  "vpn.example.com": "vpn.example.com",
  "This doesn't resolve to an address on this node.": "Это имя не разрешается в адрес этой ноды.",
  "Every picker that asks for a host offers these — interfaces, turn proxies, WDTT and csqtt. They do not change what clients dial; the ingress address above does that.": "Эти имена предлагаются везде, где спрашивают хост — интерфейсы, turn-прокси, WDTT и csqtt. Они не меняют то, что набирают клиенты: за это отвечает адрес входа выше.",
  "other names": "другие имена",
  "Use a different token": "Другой токен",
  "Transferred here": "Перенесён сюда",
  "Arrived from *{v1}* on *{v2}*.": "Прибыл с *{v1}* — *{v2}*.",
  "{date} at {time}": "{date} в {time}",
  "an unrecorded time": "неизвестно когда",
  "It was called «{v1}» there.": "Там он назывался «{v1}».",
  "Anything from before that — its history, its stored baselines — is still on that panel. Clearing this only removes the note here; the node is not touched.": "Всё, что было до этого — история, сохранённые слепки — осталось на той панели. Очистка убирает только эту заметку; сама нода не затрагивается.",
  "Clearing…": "Очищаем…",
  "Couldn't clear it.": "Не удалось очистить.",
  "The panel changes these for you when the node comes back. An address of the old box cannot be bound on the new one, and its address is not known yet — so a listener becomes 0.0.0.0, which is every address the new box turns out to have, and a source address becomes auto. Clients are unaffected either way: a wildcard listener is what tells the panel to advertise this node's ingress name, exactly as a wg/awg interface already does. Anything not listed keeps what it has.": "Панель меняет это за вас, когда нода вернётся. Адрес старой машины нельзя занять на новой, а её адрес пока неизвестен — поэтому слушатель становится 0.0.0.0, то есть всеми адресами, какие у новой машины окажутся, а исходящий адрес — «авто». Клиентов это никак не задевает: 0.0.0.0 как раз и означает, что панель объявляет имя входа этой ноды — ровно так же, как уже делает интерфейс wg/awg. Всё, чего нет в списке, сохраняется как есть.",
  "word|endpoint": "эндпоинт",
  "word|egress": "egress",
  "word|panel source": "источник к панели",
  "word|mesh source": "источник к нодам",
  "What was armed": "Что подготовлено",
  "The command below carries a token that authenticates the node to this panel — copy the command now. You can rotate the token later if it leaks.": "Команда ниже содержит токен, которым нода подтверждает себя этой панели — скопируйте команду сейчас. Токен потом можно сменить, если он утечёт.",
  "Either works: the first is what this node runs today, and the panel follows whichever the new box reports.": "Подойдёт любая: первая — то, на чём нода работает сегодня. Но панель следует той модели, о которой сообщит новая машина.",
  "Reclaim": "Вернуть",
  "Reclaim {v1}": "Вернуть {v1}",
  "Subnet": "Подсеть",
  "Devices in its store": "Устройств в хранилище",
  "This server has no devices yet.": "Устройств пока нет.",
  "They are imported as devices, so reclaiming does not disconnect them.":
    "Они импортируются как устройства, поэтому возврат их не отключает.",
  "Must be free across the fleet. Both kinds hand out client addresses at runtime, so changing it does not invalidate anyone's credentials.": "Должна быть свободна во всём флоте. Оба вида выдают адреса клиентам во время работы, поэтому её смена не делает недействительными ничьи учётные данные.",
  "The node still runs this server, but this panel holds no record of it — so nothing starts it and nothing manages its devices. Reclaiming writes the record back from what the node reports.": "Нода всё ещё держит этот сервер, но в панели нет записи о нём — поэтому его никто не запускает и его устройствами никто не управляет. Возврат восстановит запись из того, что сообщает нода.",
  "This panel holds no record of this {v1} server, though the node still has it — so nothing starts it, its devices aren't in the roster, and a rebuild can't bring it back. Open it and Reclaim it to take it back, devices and all.": "В панели нет записи об этом сервере {v1}, хотя нода его держит — поэтому его никто не запускает, его устройств нет в ростере, а пересборка его не вернёт. Откройте его и нажмите «Вернуть», чтобы забрать его вместе с устройствами.",
  "Reclaiming…": "Возврат…",
  "Reclaimed {v1}": "{v1} возвращён",
  "Reclaimed {v1} — {v2} device(s) kept": "{v1} возвращён, устройств: {v2}",
  "Couldn't reclaim {v1}": "Не удалось вернуть {v1}",
  "Take this server back under the panel, keeping the devices in its store": "Вернуть этот сервер под управление панели, сохранив устройства из его хранилища",
  "Mesh egress IP": "IP для меша",
  "— source to dial other nodes": "— источник для других нод",
  "Which of this node's addresses it dials the other nodes' mesh links from. A single connection can still override it on its own card.": "С какого из адресов этой ноды она подключается к меш-связям других нод. Отдельное соединение может переопределить это на своей карточке.",
  "mesh egress IP → {v1}": "IP для меша → {v1}",
  "Source IP this node uses to reach the panel. Ignored on same-server installs; falls back to auto if it can't connect.":
    "Адрес источника, с которого нода обращается к панели. На установках на одном сервере игнорируется; при неудаче — авто.",
  "Mesh settings (ingress address, subnet, port, prefix, AWG) for this node are configured in {where} — select this node there.":
    "Настройки меша (адрес входа, подсеть, порт, префикс, AWG) для этой ноды задаются в {where} — выберите там эту ноду.",
  // ── the fast lane's start, Node settings → Datapath (docs/DATAPATH-PLAN.md D3) ──
  // «Быстрый путь»: fast path is what a network operator calls it, and the hint names the same thing. Top destinations is
  // named by the Overview panel's own Russian title, «Куда идёт трафик».
  "Fast lane": "Быстрый путь",
  "Starts at {v1}% CPU": "Включается при {v1}% CPU",
  // budget-ok: a full-width dropdown's face and row, measured at 390 px
  "Starts at {v1}% CPU (default)": "Включается при {v1}% CPU (по умолчанию)",
  "When forwarding keeps this node's CPU at or above this load, its established connections move to the kernel's fast path, which skips the per-packet rules. The node switches back once its CPU stays 20 points lower for about a minute. While the fast lane is on, traffic by category and Top destinations are read from short samples, and a new block can take a few seconds to cut a connection that is already open.":
    "Когда пересылка трафика держит CPU этой ноды на этом уровне или выше, её установленные соединения переходят на быстрый путь ядра, в обход правил, которые проверяют каждый пакет. Нода возвращается на обычный путь, когда CPU около минуты держится на 20 пунктов ниже. Пока быстрый путь включён, трафик по категориям и «Куда идёт трафик» считаются по коротким выборкам, а новая блокировка может оборвать уже открытое соединение только через несколько секунд.",
  "The current token stops working immediately. Re-enroll the node with the new token or it will go offline.":
    "Текущий токен перестанет работать сразу. Переподключите ноду с новым токеном, иначе она уйдёт в офлайн.",
  "This cuts {name} off {now} without waiting for it to confirm — {dropped}. Use this only when the server is unreachable. This can't be undone.":
    "Отрежет {name} {now}, не дожидаясь подтверждения — {dropped}. Делайте это, только если сервер недоступен. Отменить нельзя.",
  "immediately": "немедленно",
  "{n} that live only here are dropped": "{n} только здесь — будут отброшены",
  // budget-ok: inside notice prose, wraps
  "devices that live only here are dropped": "устройства, которые есть только здесь, будут отброшены",
  "Type {phrase} to confirm": "Подтвердите вводом {phrase}",
  "{flagged} Run the command below on the node — it'll sign off and disappear here automatically. If you've lost access to the server, use {force} to cut it off.":
    "{flagged} Выполните команду ниже на ноде — она отпишется и исчезнет отсюда сама. Если доступа к серверу нет, воспользуйтесь {force}.",
  "Flagged for removal.": "Помечена на удаление.",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Set in the node's configuration, then rebuild":
    "Задайте в конфигурации ноды и пересоберите",
  "Removing the module stops swg-noded / swg-agent but does not tell the panel — Force remove clears it here.":
    "Удаление модуля остановит swg-noded / swg-agent, но не сообщит панели — «Принудительно удалить» очистит запись здесь.",
  "This node is managed declaratively. Remove it from the configuration that declares it and rebuild — it won't sign off on its own, so Force-remove it here afterwards. It keeps serving its {v1} until then.":
    "Эта нода управляется декларативно. Удалите её из конфигурации, которая её объявляет, и пересоберите — сама она не отметится об уходе, поэтому потом удалите её здесь через «Принудительно удалить». До этого она продолжает обслуживать свои {v1}.",
  "Force remove now": "Удалить принудительно",
  "Run on the node to uninstall + sign off": "Выполните на ноде, чтобы удалить и отписаться",

  // ── peer view, QR carousel, subscriptions, VK links (js/peer-ui.js) ────────────────────────────
  // "Subscription" here is the panel's shareable per-user QR page, not a paid plan — «подписка» carries that
  // in Russian too, and the sub page itself already uses the word.
  "Previous": "Назад",
  "Unlock the Encryption Vault to see configs, QR codes and the subscription link.":
    "Откройте хранилище шифрования, чтобы увидеть конфиги, QR и ссылку на подписку.",
  "Trust this device and keep it unlocked": "Доверять этому устройству и не запирать",
  "Settings → Subscriptions": "Настройки → Подписки",
  "No subscription link yet — enable one to share this user's QRs.":
    "Ссылки на подписку ещё нет — включите её, чтобы делиться QR этого пользователя.",
  "Enable subscription": "Включить подписку",
  "Subscription link": "Ссылка на подписку",
  "— this user's shareable QR page": "— страница с QR этого пользователя",
  "Building link…": "Собираем ссылку…",
  "Rotate token": "Сменить токен",
  // budget-ok: subscription row button, row wraps
  "Disable URL": "Отключить ссылку",
  "Open this device's configs": "Открыть конфиги этого устройства",
  // budget-ok: icon-button tooltip, no box
  "Copy subscription link": "Скопировать ссылку на подписку",
  // budget-ok: empty-state block, wraps
  "This user has no devices yet.": "У этого пользователя пока нет устройств.",

  // VK call links — the room a turn proxy pulls TURN credentials from. "VK" stays as-is.
  // budget-ok: field <label>, its own line
  "VK call link": "Ссылка на звонок VK",
  // budget-ok: field-label suffix, wraps with the label
  "Saved": "Сохранено",
  "Failed": "Ошибка",
  "Manage": "Править",
  // budget-ok: hint line above a mono example, wraps
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Add link": "Добавить ссылку",
  "Set as the primary link": "Сделать основной",
  "Remove this link": "Удалить ссылку",
  "No VK links for this user yet — panel is using your {test} link to build turn configs. Fix before distributing.":
    "У пользователя пока нет ссылок VK — панель собирает turn-конфиги с вашей {test} ссылкой. Исправьте до раздачи.",
  "test": "тестовой",
  "Right now their subscription page will show the turn configs {without} a VK link, so they'd have to add one in their turn app.":
    "Сейчас на странице подписки turn-конфиги будут {without} ссылки VK — её придётся добавить прямо в turn-приложении.",
  "without": "без",
  "No VK call link set — configs carry a placeholder. Set it in {where}.":
    "Ссылка на звонок VK не задана — в конфигах стоит заглушка. Задайте её в {where}.",
  "Panel settings → Turn proxies": "Настройки панели → Turn-прокси",
  "Using the panel's fallback VK call link — this user has none of their own. Their subscription page hands out a link without it, so set a VK link on the user before sending them there.":
    "Используется запасная VK-ссылка панели — своей у этого пользователя нет. На его странице подписки ссылка будет выдана без неё, поэтому задайте пользователю VK-ссылку, прежде чем отправлять его туда.",
  "No VK call link on this user — the link won't authenticate until one is set.":
    "У пользователя нет ссылки на звонок VK — ссылка не пройдёт авторизацию, пока её не зададут.",

  // Encryption key sheet
  "Save your encryption key": "Сохраните ключ шифрования",
  "I've saved it": "Я сохранил",
  "Config encryption is on. This key protects every stored client config and subscription link — the panel only ever stores it wrapped under your password, so {only}.":
    "Шифрование конфигов включено. Этот ключ защищает все сохранённые конфиги клиентов и ссылки на подписки — панель хранит его только запечатанным под вашим паролем, поэтому {only}.",
  "this is the only copy in the clear": "это единственная копия в открытом виде",
  "Store it in a password manager. It's what gets you back to your configs if your panel password is ever reset from the server — and anyone who holds it can read them, so treat it like a password. You can see it again any time from {where} while the vault is unlocked.":
    "Храните его в менеджере паролей. Именно он вернёт вам доступ к конфигам, если пароль панели сбросят с сервера, — и любой, у кого он есть, сможет их прочитать, так что относитесь к нему как к паролю. Посмотреть его снова можно в {where}, пока хранилище открыто.",
  "Settings → Client configs": "Настройки → Конфиги клиентов",
  "Encryption key copied": "Ключ шифрования скопирован",
  "Download": "Скачать",
  "Download .txt": "Скачать .txt",

  // Peer / user edit + the config cards
  "Name": "Имя",
  "Tag": "Тег",
  "Friend, Family, Work…": "Друг, Семья, Работа…",
  "Note": "Заметка",
  "Uses iPhone and router": "iPhone и роутер",
  "Access expires": "Доступ истекает",
  "— the whole subscription; blank = never": "— вся подписка; пусто = никогда",
  "On this date the subscription and all its devices stop working (they reappear if you extend it). A device's own expiry can't be later than this.":
    "В эту дату подписка и все её устройства перестают работать (и вернутся, если продлить). Срок отдельного устройства не может быть позже.",
  "Name can't be empty.": "Имя не может быть пустым.",
  "Subscription expiry can't be earlier than a device's expiry ({date}).":
    "Срок действия подписки не может быть раньше срока действия устройства ({date}).",
  "Clear": "Очистить",
  // budget-ok: sheet-foot button, foot has a grow spacer
  // Five buttons share one flex row in the user-edit footer. With the literal «Удалить пользователя» the row
  // overflowed by 158px; the card is already the user's, so the noun is redundant. Measured after the change.
  "Delete user": "Удалить",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Save": "Сохранить",
  "Saving…": "Сохраняю…",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Add": "Добавить",
  "Adding…": "Добавляю…",
  "Add webhook": "Добавить вебхук",
  "Edit webhook": "Изменить вебхук",
  // budget-ok: confirm sheet title, 620px wide
  "Save settings": "Сохранить настройки",
  "Enable": "Включить",
  // The doughnut ring labels are traffic DIRECTIONS, not the "Download" button in the vault sheet.
  "traffic|Download": "Приём",
  "traffic|Upload": "Отдача",
  // budget-ok: confirm sheet title, 620px wide
  "Delete user · {name}": "Удалить пользователя · {name}",
  // budget-ok: button tooltip, no box
  "Rotate the keys of every device this user holds — all configs/links must be re-imported":
    "Сменить ключи у всех устройств этого пользователя — все конфиги и ссылки придётся импортировать заново",
  "No turn-proxy forwards to this interface.": "Ни один turn-прокси не ведёт на этот интерфейс.",
  "Device": "Устройство",
  // .turncfg-os and .turncfg-app are flex rows at opposite ends of ONE line (margin-left:auto), so both
  // labels share the width. The panel already calls these "client apps" — «Клиент» is accurate and fits.
  "App": "Клиент",
  "Config": "Конфиг",
  "Turn": "Turn",
  "Generate turn-proxy client configs": "Собрать клиентские конфиги turn-прокси",
  // budget-ok: icon-button tooltip, no box
  "Copy command": "Скопировать команду",
  // budget-ok: icon-button tooltip, no box
  "Copy link": "Скопировать ссылку",
  "QR image": "Картинка QR",
  // budget-ok: toast, wraps
  "Link copied": "Ссылка скопирована",
  "Config copied": "Конфиг скопирован",
  // budget-ok: toast, wraps
  "WDTT link copied": "Ссылка WDTT скопирована",
  // budget-ok: toast, wraps
  "Wrap key copied": "Ключ обёртки скопирован",
  // budget-ok: icon-button tooltip, no box
  "Copy wrap key": "Скопировать ключ обёртки",
  "· key": "· ключ",
  "Primary connection — click to mark it a backup":
    "Главное подключение — нажмите, чтобы сделать резервным",
  "Backup connection — click to clear the label":
    "Резервное подключение — нажмите, чтобы снять метку",
  "Unmarked — click to make it the primary connection":
    "Без метки — нажмите, чтобы сделать главным",
  "label|Unmarked": "Без метки",
  "Primary": "Главный",
  "Alternatives": "Другие варианты",
  "No client app for this device.": "Для этого устройства нет клиента.",
  "WDTT link unavailable — the server isn't reporting yet.": "Ссылка WDTT недоступна — сервер ещё не отчитался.",
  "WDTT · keyless (server-minted key)": "WDTT · без ключа (ключ выдаёт сервер)",
  "— assigned on first connect": "— выдаётся при первом подключении",

  // ── Overview dashboard (js/screen-overview.js) ─────────────────────────────────────────────────
  // Section titles are terse noun phrases, matching the English. The subtitle beside each is lowercase.
  "Fleet": "Флот",
  "Fleet throughput": "Трафик флота",
  "Distribution": "Распределение",
  "Traffic flow map": "Карта потоков",
  "Top nodes by devices": "Ноды по числу устройств",
  "Top nodes by traffic": "Ноды по трафику",
  "Top talkers": "Самые активные",
  "Top destinations": "Куда идёт трафик",
  "Traffic by exit": "Трафик по exit'ам",
  "Recent activity": "Последние действия",
  "Needs attention": "Требует внимания",
  "Protection": "Защита",
  "Online now": "Сейчас онлайн",
  "Sync": "Синхр.",
  "{n} of {total}": "{n} из {total}",
  "{n} alerting": "{n} с тревогой",
  "live connections →": "активные соединения →",
  "assigned · unassigned": "назначенных · свободных",
  "selected nodes": "выбранные ноды",
  "whole fleet": "весь флот",
  "signal flow · by category": "поток трафика · по категориям",
  "total devices": "всего устройств",
  "online now": "сейчас онлайн",
  "online · {range}": "онлайн · {range}",
  "{range} · by volume": "{range} · по объёму",
  "by live throughput": "по текущей скорости",
  "categories overlap": "категории пересекаются",
  "of {dn} and {up} total": "из {dn} и {up} всего",
  "what blocking caught & is filtering": "что поймала и фильтрует блокировка",
  "Who": "Кто",
  "latest first": "сначала свежие",
  "Prev": "Назад",
  "Next": "Дальше",
  "Show all history »": "Вся история »",
  "Every device is in place and reporting. No drift across the fleet.":
    "Все устройства на месте и отчитываются. Расхождений по флоту нет.",
  "gathering — no history yet": "собираем — истории пока нет",
  // budget-ok: empty state inside the chart area, its own block
  "gathering — fills as it polls": "собираем — заполнится по мере опросов",
  "No servers configured in fleet.json.": "В fleet.json не настроено ни одного сервера.",
  "No nodes selected.": "Ноды не выбраны.",
  "No nodes yet": "Нод пока нет",
  "Add your first entry server to start adding devices. The panel stays the source of truth — each node syncs to it over outbound HTTPS.":
    "Добавьте первый входной сервер, чтобы начать добавлять устройства. Панель остаётся источником истины — каждая нода синхронизируется с ней по исходящему HTTPS.",
  // budget-ok: sheet title and a toolbar button, both size to content
  "Add node": "Добавить ноду",
  "Traffic by node": "Трафик по нодам",
  "Connections by node": "Подключения по нодам",
  "Traffic by interface": "Трафик по интерфейсам",
  "Connections by interface": "Подключения по интерфейсам",
  "Traffic by turn-proxy": "Трафик по turn-прокси",
  "Connections by turn-proxy": "Подключения по turn-прокси",
  "↓ ingress": "↓ входящий",
  "↑ egress": "↑ исходящий",
  "Flow animation (saved for everyone)": "Анимация потока (сохраняется для всех)",
  "Silence": "Заглушить",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Run update": "Запустить обновление",
  "Reissue certificate": "Перевыпустить сертификат",
  "Issuing the subscription certificate…": "Выпускаем сертификат подписки…",
  "The subscription service is installed — what is missing is its certificate, which only a reissue can create. “Run update” cannot fix this one.":
    "Служба подписок установлена — не хватает её сертификата, а его создаёт только перевыпуск. «Запустить обновление» здесь не поможет.",
  "“Run update” reinstalls anything missing and re-enables the service — the same repair the Update button runs. A service that keeps crashing needs the logs above.":
    "«Запустить обновление» доустановит недостающее и включит службу — то же самое делает кнопка обновления. Если служба падает снова и снова, смотрите логи выше.",

  // The dashboard rail's jump menu. Its labels are shorter than the section headings they jump to — the rail
  // is a narrow collapsed strip that slides its labels out on hover.
  "nav|Fleet": "Флот",
  "nav|Distribution": "Распределение",
  "nav|Traffic flow": "Потоки",
  "nav|Top charts": "Топ-графики",
  "nav|Activity log": "Журнал",

  // Dashboard range picker. Two cases because the panel uses both: capitalised on the rail buttons,
  // lowercase inside a section subtitle.
  "range|Live": "Сейчас",
  "range|Hour": "Час",
  "range|Day": "Сутки",
  "range|Week": "Неделя",
  "range|Month": "Месяц",
  "range|live": "сейчас",
  "range|hour": "за час",
  "range|day": "за сутки",
  "range|week": "за неделю",
  "range|month": "за месяц",

  // ── Peers / Users / Live / Activity screens (js/screen-roster.js) ──────────────────────────────
  // Section headings are plain nouns; the panel's nav already says where you are, so they stay terse.
  "Devices on": "Устройства на",
  // budget-ok: measured — Overview stat cards are a fixed 235px and the label does not clip
  "Users": "Пользователи",
  "Overview": "Обзор",
  "Activity history": "История действий",
  "Unmanaged here": "Не под управлением",
  // budget-ok: section <h2>, its own line
  "Unassigned devices": "Устройства без пользователя",
  // budget-ok: measured — same 553px search box
  "Search title, user, address…": "Поиск по имени, пользователю, адресу…",
  // budget-ok: measured — 368px in a 553px search box
  "Search users, tags, notes, devices…": "Поиск по пользователям, тегам, заметкам, устройствам…",
  // budget-ok: measured — same 553px search box
  "Search users, tags, devices…": "Поиск по пользователям, тегам, устройствам…",
  // budget-ok: measured — same 553px search box
  "Search device, user, endpoint, IP…": "Поиск по устройству, пользователю, эндпоинту, IP…",
  "Search action, name, detail…": "Поиск по действию, имени, деталям…",
  // budget-ok: measured — 191px button in a 1216px toolbar with a grow spacer, no overflow
  "New user": "Новый пользователь",
  // budget-ok: icon-button tooltip, no box
  "Edit user": "Изменить пользователя",
  // budget-ok: icon-button tooltip, no box
  "Add device": "Добавить устройство",
  "Delete entry": "Удалить запись",
  "Restore all dangling": "Восстановить потерянные",
  "Fix all broken": "Исправить неверные",
  // budget-ok: hover caption on a toolbar button, no box
  "Recreate every missing interface shown here with its original identity":
    "Пересоздать каждый показанный здесь пропавший интерфейс с его исходной идентичностью",
  // budget-ok: hover caption on a toolbar button, no box
  "Assign each broken device shown here the next free in-subnet address":
    "Выдать каждому показанному здесь устройству с неверным адресом следующий свободный адрес в подсети",
  // budget-ok: button tooltip, no box
  "Show only online connections": "Показывать только активные соединения",
  "{n} shown · {online} online": "показано {n} · онлайн {online}",
  "Never": "Никогда",
  // budget-ok: empty-state block, wraps
  "No devices match.": "Нет подходящих устройств.",
  "No devices yet — {add}.": "Устройств пока нет — {add}.",
  "add one": "добавьте",
  // budget-ok: empty-state block, wraps
  "No users yet": "Пользователей пока нет",
  "Create a user, then add devices for them — or create a device on the Devices screen and assign it later.":
    "Создайте пользователя и добавьте ему устройства — или создайте устройство на экране «Устройства» и назначьте его позже.",
  "Nothing matches": "Ничего не подходит",
  "Clear the search.": "Очистите поиск.",
  "Clear the filters.": "Сбросьте фильтры.",
  "Clear all activity?": "Очистить всю историю?",
  // budget-ok: empty-state block, wraps
  "No users online": "Нет пользователей онлайн",
  "No devices online": "Нет устройств онлайн",
  "No user has an online device right now.": "Сейчас ни у кого нет активных устройств.",
  "No connections online": "Нет активных соединений",
  "No device is online with these filters.": "С этими фильтрами нет активных устройств.",
  // budget-ok: button tooltip, no box
  "Hide device traffic": "Скрыть трафик устройств",
  // budget-ok: button tooltip, no box
  "Show device traffic": "Показать трафик устройств",
  "All actions": "Все действия",
  "Clear history": "Очистить историю",
  "Loading…": "Загрузка…",
  "No activity yet": "Действий пока нет",
  "Operator actions across the panel will show up here.": "Здесь появятся действия оператора по всей панели.",
  "Try a different search or filter.": "Попробуйте другой запрос или фильтр.",
  // Activity feed action labels — past-tense neuter, agreeing with the implied «действие»
  "event|Added": "Добавлено",
  "event|Changed": "Изменено",
  "event|Removed": "Удалено",

  // ── app shell: address move, update pill, login (app.js) ───────────────────────────────────────
  "Move cancelled — the panel stays on this address.": "Переезд отменён — панель остаётся на этом адресе.",
  "Couldn't cancel the move.": "Не удалось отменить переезд.",
  "You're on a previous panel address.": "Вы на прежнем адресе панели.",
  "The panel is accessible at {v1}": "Панель доступна по адресу {v1}",
  "The panel will be accessible at {v1}": "Панель будет доступна по адресу {v1}",
  "The panel didn't answer. It may be restarting, or this tab may be on an address that no longer serves it — reload the page to see where things stand.": "Панель не ответила. Возможно, она перезапускается, либо эта вкладка открыта по адресу, который её больше не отдаёт — перезагрузите страницу, чтобы увидеть текущее состояние.",
  "*The panel is served on `127.0.0.1:{v1}` on the server*, which nothing outside that machine can open. It is plain HTTP on purpose: the traffic never crosses a network, and a certificate issued for your panel's domain would only mis-name itself on a loopback address.": "*Панель отдаётся на `127.0.0.1:{v1}` на самом сервере*, и открыть этот адрес снаружи машины невозможно. Это намеренно обычный HTTP: трафик не выходит в сеть, а сертификат, выписанный на домен панели, на loopback-адресе только назвался бы чужим именем.",
  "This host's Access screen is read-only, so the option *is* the switch — there is nothing to turn on here. Give the panel a console port in your configuration and rebuild; the console moves there, and this section then shows the tunnel command for it.": "Экран доступа на этом хосте только для чтения, поэтому сам параметр *и есть* переключатель — включать здесь нечего. Задайте панели порт консоли в своей конфигурации и пересоберите; консоль переедет туда, а этот раздел покажет команду для туннеля.",
  "the private-access option": "параметр приватного доступа",
  "The panel is now reached at {addr}.": "Теперь панель доступна по адресу {addr}.",
  "Cancel the move — keep this address": "Отменить переезд — оставить этот адрес",
  "Go to the current address ↗": "Перейти на текущий адрес ↗",
  "New address confirmed": "Новый адрес подтверждён",
  "Got it": "Понятно",
  "This is now the address the panel is reached at, and you're signed in here. You can close the other tab — it's on the previous address.":
    "Теперь панель доступна по этому адресу, и вы здесь авторизованы. Прежнюю вкладку можно закрыть — она на старом адресе.",
  "Couldn’t confirm the new address": "Не удалось подтвердить новый адрес",
  "OK": "ОК",
  "The confirmation didn’t match a pending change.": "Подтверждение не совпало ни с одним ожидающим изменением.",
  " The panel kept its current address.": " Панель осталась на текущем адресе.",

  // The update pill is a narrow slot in the header — these stay as short as the English.
  "Changelog": "Изменения",
  "repairing": "починка",
  "repaired": "починено",
  // budget-ok: measured — 97px -> 111px in the header slot
  "repair failed": "починка не удалась",
  "Dismiss": "Скрыть",
  "repairing…": "починка…",
  "updating…": "обновление…",
  "checking…": "проверка…",
  "update to": "обновить до",
  // budget-ok: MEASURED in the header slot — the pill goes 131px -> 191px and the header absorbs it at a
  // normal width (no overflow). Below ~1000px the header overflows in ENGLISH too (222px at 900px), so the
  // narrow-width problem is the header's own, not this string's; kept correct rather than trimmed for it.
  "fix {count}": "исправить {count}",
  // budget-ok: hover caption, no box
  "This panel is on the latest version": "На этой панели последняя версия",
  // budget-ok: hover caption on an icon button, no box
  "Check status": "Проверить состояние",

  // ── sign-in and vault reconnect (app.js) ───────────────────────────────────────────────────────
  // The heading is a NOUN, the button an IMPERATIVE — English reuses one word for both, Russian shouldn't.
  "Sign in": "Вход",
  "button|Sign in": "Войти",
  "Signing in…": "Вхожу…",
  "Username": "Логин",
  "Password": "Пароль",
  "Login failed.": "Не удалось войти.",
  "Couldn't reach the panel.": "Панель недоступна.",
  "Can't reach the panel": "Панель недоступна",
  "Two-factor": "Второй фактор",
  "Enter the 6-digit code from your authenticator app, or a recovery code.":
    "Введите 6-значный код из приложения-аутентификатора или код восстановления.",
  "Authentication code": "Код подтверждения",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Verify": "Подтвердить",
  // budget-ok: sheet-foot button, foot has a grow spacer
  "Verify & enable": "Подтвердить и включить",
  "Verifying…": "Проверяю…",
  // budget-ok: login-card <h2>, full width
  "Reconnect your vault": "Подключите хранилище заново",
  // swg-passwd is a command name and stays monospace and untranslated; "untouched" is the bold reassurance.
  "Your password was changed with {cmd}, which runs on the server and can't reach your encryption key. Your stored configs, QR codes and subscription links are {safe} — the vault just needs reconnecting.":
    "Пароль был изменён командой {cmd}, которая работает на сервере и не может добраться до вашего ключа шифрования. Сохранённые конфиги, QR и ссылки на подписки {safe} — хранилище нужно просто подключить заново.",
  "untouched": "не пострадали",
  "Old panel password, or your encryption key": "Старый пароль панели или ваш ключ шифрования",
  "Password or encryption key": "Пароль или ключ шифрования",
  "The encryption key is the one shown when this panel set up encryption — you were asked to save it.":
    "Ключ шифрования — это тот, что панель показала при настройке шифрования и просила сохранить.",
  // budget-ok: login-card button, width:100%
  "Reconnect vault": "Подключить хранилище",
  "Reconnecting…": "Подключаю…",
  "Skip for now": "Пока пропустить",
  "That didn't unlock the Encryption Vault.": "Это не открыло хранилище шифрования.",
  // budget-ok: toast, wraps
  "Encryption Vault reconnected.": "Хранилище шифрования подключено заново.",

  // ── encryption vault + QR (js/crypto.js) ───────────────────────────────────────────────────────
  // "Encryption Vault" is a product concept the panel names in its own Settings, so it keeps a consistent
  // Russian name — «Хранилище шифрования» — everywhere it appears rather than being paraphrased per screen.
  "Subscribed users need nothing": "Подписчикам ничего не нужно",
  " — their subscription page serves the corrected config automatically; only manually-shared QR codes / configs need re-distributing.":
    " — их страница подписки сама отдаёт исправленный конфиг; раздать заново нужно только QR и конфиги, отправленные вручную.",
  // budget-ok: toast, wraps
  "Encryption Vault locked on this device.": "Хранилище шифрования заблокировано на этом устройстве.",
  "No Encryption Vault is set up yet — set one up in {where}, then try again.":
    "Хранилище шифрования ещё не настроено — настройте его в {where} и повторите.",
  "Settings → Client configs → Encryption": "Настройки → Конфиги клиентов → Шифрование",
  // The QR failure text sits inside the QR square itself — two short lines, so both stay short.
  "config too large": "конфиг слишком",
  "to encode as QR": "большой для QR",
  "config too large to encode": "конфиг слишком большой для QR",
  // budget-ok: hover caption, no box
  "Tap to enlarge for scanning": "Нажмите, чтобы увеличить для сканирования",
  "config QR": "QR конфига",
  // budget-ok: QR overlay caption, centred under a 920px image
  "Scan in WireGuard / AmneziaWG": "Отсканируйте в WireGuard / AmneziaWG",
  // budget-ok: toast, wraps
  "QR too large to copy as an image.": "QR слишком большой, чтобы скопировать картинкой.",
  // budget-ok: toast, wraps
  "This browser can't copy an image.": "Этот браузер не умеет копировать картинки.",
  "{what} copied.": "{what} скопирован.",
  // budget-ok: toast, wraps
  "Copy failed.": "Не удалось скопировать.",
  "That password didn’t unlock the Encryption Vault.": "Этот пароль не открыл хранилище шифрования.",
  "Enter your password to continue": "Введите пароль, чтобы продолжить",
  // budget-ok: sheet-foot button, foot has a grow spacer
  // budget-ok: sheet-foot buttons — the foot has a grow spacer, so they widen into slack
  "Skip": "Пропустить",
  "Unlocking…": "Открываю…",
  // budget-ok: sheet-foot button, sits beside Skip
  "Unlock vault": "Открыть хранилище",
  // budget-ok: sheet-foot button, measured against Skip
  "Unlock": "Открыть",
  "This action needs your Encryption Vault, which isn’t unlocked in this session.":
    "Для этого действия нужно хранилище шифрования, а в этой сессии оно не открыто.",
  "Panel password": "Пароль панели",
  "Keep this device unlocked": "Не запирать на этом устройстве",
  "Stay unlocked across restarts on this device — the key is stored only here, never sent to the server.":
    "Оставаться открытым после перезапусков на этом устройстве — ключ хранится только здесь и никогда не уходит на сервер.",
  "If you skip:": "Если пропустить:",
  "the action completes, but anything that needed the key won’t be saved.":
    "действие выполнится, но всё, чему нужен был ключ, не сохранится.",
  // budget-ok: grid empty state, its own block
  "No matches": "Ничего не найдено",
  "No devices here": "Здесь нет устройств",
  "Try a different search.": "Попробуйте другой запрос.",
  "Create one, or copy an existing device onto this interface.": "Создайте устройство или скопируйте существующее на этот интерфейс.",
  "No devices yet.": "Устройств пока нет.",

  // ── Settings: addresses, TLS, encryption, routing lists, turn, subscriptions, 2FA ──
  "The panel POSTs a signed JSON body to your endpoint when a device is added/removed or a node goes online/offline. Use them for alerting or automation.":
    "Панель шлёт на ваш адрес подписанный JSON, когда устройство добавили или убрали и когда нода ушла в офлайн. Годится для оповещений и автоматизации.",
  "the new path": "новый путь",
  // the change of the panel's address (docs/ACCESS-STAGED-1814-DESIGN.md §10)
  "The panel's address is changing": "Адрес панели меняется",
  "addr|Now": "Сейчас",
  "addr|Will be": "Станет",
  "addr|Cancel": "Отменить",
  "The server has ufw turned on. If the new address does not open, allow the port there:": "На сервере включён ufw. Если новый адрес не открывается, разрешите порт на сервере:",
  "Reason: {v1}": "Причина: {v1}",
  "works": "работает",
  "waits for you": "ждёт вас",
  "answers": "отвечает",
  "being checked": "проверяется",
  "restarting": "перезапускается",
  "being cancelled": "отменяется",
  "the certificate is being issued": "выпускается сертификат",
  "the same address, a new certificate": "тот же адрес, новый сертификат",
  "Open the new address. If it opens, the panel stays on it. If it does not, everything stays as it is now in {v1}.":
    "Откройте новый адрес. Если он откроется, панель останется на нём. Если нет, через {v1} всё останется как сейчас.",
  "Open the new address": "Открыть новый адрес",
  "Check and finish": "Проверить и закончить",
  "Restart on the new address": "Перезапустить на новом адресе",
  "Try again": "Повторить",
  "The servers are learning the new address first": "Сначала серверы узнают новый адрес",
  "The server itself could not open it. If it does not open for you either, check the DNS record and the firewall.":
    "Сам сервер открыть его не смог. Если он не откроется и у вас, проверьте запись DNS и файрвол.",
  "You are in the panel through the tunnel, and the tunnel does not change. Press “Check and finish” once the new address opens for your servers. If you don't, everything stays as it is now in {v1}.":
    "Вы в панели через туннель, туннель не меняется. Нажмите «Проверить и закончить», когда новый адрес будет открываться для ваших серверов. Если не нажать, через {v1} всё останется как сейчас.",
  "The certificate for the new address is being issued. This can take a few minutes.":
    "Выпускается сертификат для нового адреса. Это может занять несколько минут.",
  "The panel is checking that the new address answers. This takes up to a minute.": "Панель проверяет, отвечает ли новый адрес. Это до минуты.",
  "The port and the certificate are being checked. This can take a few minutes; nothing has changed yet.":
    "Проверяются порт и сертификат. Это может занять несколько минут, пока ничего не изменилось.",
  "The panel is restarting on the new address. This can take a few minutes.":
    "Панель перезапускается на новом адресе. Это может занять несколько минут.",
  "The panel is going back to the previous address. This can take a few minutes.":
    "Панель возвращается на прежний адрес. Это может занять несколько минут.",
  "The panel could not go back to the previous address: {v1}": "Панель не смогла вернуться на прежний адрес: {v1}",
  "The subscription page is moving": "Страница подписок переезжает",
  "The subscription page is getting a new certificate": "Страница подписок получает новый сертификат",
  "The panel's address does not change. This can take a few minutes.": "Адрес панели не меняется. Это может занять несколько минут.",
  "As soon as the panel has restarted, point nginx at the new port: the panel opens again once nginx leads there.":
    "Как только панель перезапустится, направьте nginx на новый порт: панель откроется, когда nginx поведёт туда.",
  "The panel has moved. The subscription page is moving after it.": "Панель переехала. Следом переезжает страница подписок.",
  "First the panel checks the port and the certificate, then it restarts on the new address. This takes a few minutes. Servers and devices work all this time. If the new address does not open within two and a half minutes, the panel goes back to the previous one by itself.":
    "Сначала панель проверит порт и сертификат, потом перезапустится на новом адресе. Это несколько минут. Серверы и устройства всё это время работают. Если новый адрес не откроется за 2,5 минуты, панель сама вернётся на прежний.",
  "The port stays the same, and a proxy that leads to 127.0.0.1 needs no change.": "Порт остаётся прежним, и прокси, который ведёт на 127.0.0.1, менять не нужно.",
  "In a tab on the panel's public address this finishes by itself in a few seconds.": "Во вкладке с публичным адресом панели всё закончится само за несколько секунд.",
  "The panel answers on both ports. Point nginx at the new one and press “Check and finish”. There is no hurry: the old port works until you finish, also after the server restarts.":
    "Панель отвечает на обоих портах. Направьте nginx на новый и нажмите «Проверить и закончить». Спешить некуда: старый порт работает, пока вы не закончите, и после перезагрузки сервера тоже.",
  "The panel answers on both addresses. Set the new one up in nginx and open it. There is no hurry: the old one works until you finish, also after the server restarts.":
    "Панель отвечает на обоих адресах. Настройте новый в nginx и откройте его. Спешить некуда: старый работает, пока вы не закончите, и после перезагрузки сервера тоже.",
  "The panel answers on both addresses. Set the new one up in nginx and press “Check and finish”. There is no hurry: the old one works until you finish, also after the server restarts.":
    "Панель отвечает на обоих адресах. Настройте новый в nginx и нажмите «Проверить и закончить». Спешить некуда: старый работает, пока вы не закончите, и после перезагрузки сервера тоже.",
  "The check did not pass: {v1}": "Проверка не прошла: {v1}",
  "Address settings": "Настройки адреса",
  "open again when the change is over": "откроются, когда смена закончится",
  "The address stayed the same": "Адрес остался прежним",
  "The panel works at {v1}, nothing has changed.": "Панель работает на {v1}, ничего не изменилось.",
  "The subscription page did not move": "Страница подписок не переехала",
  "The panel is at {v1}. The subscription page stayed at {v2}, and the links already given work.":
    "Панель теперь на {v1}. Страница подписок осталась на {v2}, выданные ссылки работают.",
  "Leave it as it is": "Оставить как есть",
  "Done: the panel is at {v1}": "Готово: панель на {v1}",
  "The change of the panel's address is not finished": "Смена адреса панели не закончена",
  "Open": "Открыть",
  "The panel is at another address now": "Панель теперь по другому адресу",
  "This address no longer answers. Sign in at the new one: {v1}": "Этот адрес больше не отвечает. Войдите по новому: {v1}",
  "It can take a few minutes to start there.": "Запуск на нём может занять несколько минут.",
  "Go there": "Перейти",
  "The panel was updated: reload the page, then change its address again.": "Панель обновилась: обновите страницу и смените адрес ещё раз.",
  "the new address was not confirmed in time": "новый адрес вовремя не подтвердили",
  "couldn't save the change ({v1}) — nothing was changed": "не удалось записать смену ({v1}), ничего не изменилось",
  "the certificate for {v1} was not issued: {v2}": "сертификат для {v1} не выдан: {v2}",
  "this panel wasn't reached on the new address (arrived on '{v1}', expected '{v2}') — open {v3} and try again":
    "запрос пришёл не на новый адрес (пришёл на «{v1}», ожидался «{v2}»): откройте {v3} и повторите",
  "the change is already confirmed": "смена уже подтверждена",
  "the change was cancelled": "смену отменили",
  "{v1} — nothing was changed. Fix it and try again, or cancel.": "{v1}: ничего не изменилось. Исправьте и повторите или отмените.",
  "the panel could not be reached on the new address, so it went back": "по новому адресу панель не открылась, поэтому она вернулась на прежний",
  "the restart onto the new address did not work: {v1}": "перезапуск на новом адресе не удался: {v1}",
  "the panel was restarted before the new address was confirmed": "панель перезапустилась раньше, чем новый адрес подтвердили",
  "This server got no answer at {v1}. On some servers that is normal. Check the name, the DNS record and the proxy, then press “Check and finish” again to save the address anyway.":
    "Этот сервер не получил ответа по адресу {v1}. На некоторых серверах это нормально. Проверьте имя, DNS-запись и прокси, затем нажмите «Проверить и закончить» ещё раз, чтобы всё равно сохранить адрес.",
  "the new address is not ready to be confirmed yet": "новый адрес ещё не готов к подтверждению",
  "confirm this change from the tab the panel is open in": "подтвердите смену из той вкладки, где открыта панель",
  "Operation cooldown.": "Операция ещё идёт.",
  "An address change is still waiting to be confirmed.": "Смена адреса ждёт подтверждения.",
  "Address changes run *one at a time* — Save is locked until it finishes. If a change is in flight, you can still cancel it from the tab that started it.":
    "Смены адреса идут *по одной* — «Сохранить» заблокировано до конца. Если смена уже запущена, отменить её можно во вкладке, где она началась.",
  "*Automatic renewal is failing.* The certificate is still valid for *{v1}* more day(s), but nothing is renewing it — check that this host is reachable by the validation method above.":
    "*Автоматическое обновление не проходит.* Сертификат ещё действует *{v1}* дн., но обновлять его некому — проверьте, что этот хост доступен для выбранного выше способа проверки.",
  "*This certificate expires in {v1} day(s).*":
    "*Этот сертификат истекает через {v1} дн.*",
  "*Nothing on this server renews this certificate.* acme.sh holds no certificate for this address, so it will expire in *{v1}* day(s) unless it is issued again.":
    "*Этот сертификат на сервере никто не обновляет.* У acme.sh нет сертификата для этого адреса, поэтому он истечёт через *{v1}* дн., если его не выпустить заново.",
  "*This certificate has expired.* Browsers refuse the panel and nodes that verify it stop syncing until it is renewed.":
    "*Срок действия этого сертификата истёк.* Браузеры не открывают панель, а ноды, которые его проверяют, не синхронизируются, пока его не обновят.",
  "Couldn't start the renewal.": "Не удалось запустить обновление.",
  "Renew the certificate now?": "Обновить сертификат сейчас?",
  "Renew now": "Обновить сейчас",
  "Renewing…": "Обновляется…",
  "acme.sh renews this certificate for another program on this server as well ({v1}) and runs that program's reload command, which may restart it — exactly as its own scheduled renewals do.":
    "acme.sh обновляет этот сертификат и для другой программы на этом сервере ({v1}) и выполняет её команду перезагрузки, которая может её перезапустить, — точно так же, как при обычных плановых обновлениях.",
  "*Renewed.* The panel now serves a certificate valid until {v1}.":
    "*Обновлено.* Панель теперь отдаёт сертификат, действующий до {v1}.",
  "*Not renewed — acme.sh says it is not due yet* (next renewal: {v1}). The certificate is valid until {v2}.":
    "*Не обновлено — acme.sh считает, что ещё рано* (следующее обновление: {v1}). Сертификат действует до {v2}.",
  "The renewal failed.": "Обновить не удалось.",
  "acme.sh holds no certificate for this address, so there is nothing to renew.":
    "У acme.sh нет сертификата для этого адреса, обновлять нечего.",
  "acme.sh said:": "acme.sh ответил:",
  "Details:": "Подробности:",
  "Nothing was renewed.": "Ничего не обновлено.",
  "*acme.sh holds a certificate from a public CA for this address, but the panel still serves its self-signed one — and acme.sh will install its next renewal over it ({v1}).* Nodes that pinned the self-signed certificate stop syncing at that moment. Switch now with *Save*, then re-run the node installer on the nodes that pinned it — on a NixOS node, clear `services.swg-node.panelTlsFingerprint` and set `verifyPanelTls = true` in its configuration.nix, run `nixos-rebuild switch` and restart `swg-noded`.":
    "*У acme.sh есть сертификат публичного CA для этого адреса, но панель всё ещё отдаёт самоподписанный — и acme.sh установит поверх него своё следующее обновление ({v1}).* Ноды, закрепившие самоподписанный сертификат, в этот момент перестанут синхронизироваться. Замените его сейчас кнопкой *Сохранить*, затем перезапустите установщик ноды на нодах, которые его закрепили; на ноде NixOS очистите `services.swg-node.panelTlsFingerprint` и задайте `verifyPanelTls = true` в её configuration.nix, выполните `nixos-rebuild switch` и перезапустите `swg-noded`.",
  "*acme.sh holds a certificate from a public CA for this address, but the panel still serves its self-signed one.* It is not swapped automatically: nodes that pinned the self-signed certificate would stop syncing. Switch it here with *Save*, then re-run the node installer on the nodes that pinned it — on a NixOS node, clear `services.swg-node.panelTlsFingerprint` and set `verifyPanelTls = true` in its configuration.nix, run `nixos-rebuild switch` and restart `swg-noded`.":
    "*У acme.sh есть сертификат публичного CA для этого адреса, но панель всё ещё отдаёт самоподписанный.* Автоматически он не заменяется: ноды, закрепившие самоподписанный сертификат, перестали бы синхронизироваться. Замените его здесь кнопкой *Сохранить*, затем перезапустите установщик ноды на нодах, которые его закрепили; на ноде NixOS очистите `services.swg-node.panelTlsFingerprint` и задайте `verifyPanelTls = true` в её configuration.nix, выполните `nixos-rebuild switch` и перезапустите `swg-noded`.",
  "a certificate renewal is running — try again when it has finished (a minute or two)":
    "идёт обновление сертификата — повторите, когда оно закончится (минута-другая)",
  "acme.sh renewed the certificate, but the panel did not install it.": "acme.sh обновил сертификат, но панель его не установила.",
  "a renewal is already running": "обновление уже идёт",
  "an address change is waiting to be confirmed — confirm or cancel it first, then renew":
    "смена адреса ждёт подтверждения — сначала подтвердите или отмените её, затем обновляйте",
  "This panel runs in a container, which renews its certificate itself every 12 hours — restart the container to renew now.":
    "Панель работает в контейнере, который сам обновляет сертификат каждые 12 часов — чтобы обновить сейчас, перезапустите контейнер.",

  "*This certificate should already have been renewed.* It has *{v1}* hour(s) left.":
    "*Этот сертификат уже должен был обновиться.* До его истечения осталось *{v1}* ч.",
  "*Another program on this server renews this certificate* — acme.sh installs each renewal to `{v1}`. The panel takes the renewed certificate from acme.sh within 6 hours, so both keep working.":
    "*Этот сертификат обновляет другая программа на сервере* — acme.sh кладёт каждое обновление в `{v1}`. Панель забирает обновлённый сертификат из acme.sh в течение 6 часов, так что работают обе.",
  "How TLS is terminated — this decides which ports are valid below. One choice issues both certificates (the panel's and swg-sub's, always separate keys).":
    "Где завершается TLS — от этого зависит, какие порты ниже допустимы. Один выбор выпускает оба сертификата (панели и swg-sub, ключи всегда разные).",
  "This box's own node reaches the panel on {v1} — a dedicated plain-HTTP loopback port, served at the root. It's set at install and a public address, port, path, or certificate change never moves it, so the co-located node never loses the panel.":
    "Нода на этой же машине подключается к панели по {v1} — отдельный порт без TLS на localhost, в корне сайта. Он задаётся при установке, и смена публичного адреса, порта, пути или сертификата не влияет на доступ, поэтому локальная нода не теряет панель.",
  " Saving binds `{v1}` *alongside* the current port (both keep serving) — you then re-point your reverse proxy and confirm to drop the old one, with no downtime. External nodes dial your public URL through the proxy, so they don't change; only a co-located node that dials the panel on `127.0.0.1` needs its `panel.url` port updated too.":
    " При сохранении `{v1}` поднимется *вместе* с текущим портом (работают оба) — затем перенастройте прокси и подтвердите, чтобы убрать старый, без простоя. Внешние ноды ходят на публичный адрес через прокси, им менять нечего; только ноде на этой же машине, который ходит на `127.0.0.1`, нужно поправить порт в `panel.url`.",
  " The public URL is served by *your reverse proxy*, not the panel — make sure the proxy serves it (server_name / TLS cert / path) before relying on it. The panel's own mount path stays `SWG_PANEL_BASE`. Nodes are told this URL as their dial address, so external nodes re-point to it on their next sync — make sure they can reach it; one that can't must have its `panel.url` updated by hand.":
    " Публичный адрес отдаёт *ваш обратный прокси*, а не панель — прежде чем на него полагаться, проверьте прокси (server_name, сертификат, путь). Свой путь монтирования панель берёт из `SWG_PANEL_BASE`. Нодам этот адрес сообщается как адрес подключения, так что внешние перейдут на него при следующей синхронизации — убедитесь, что он им доступен; кому нет, тому `panel.url` придётся править вручную.",
  "*Nodes re-point themselves.* On save, online nodes learn the new address on their next sync and switch to it — the old address stays reachable for ~3 minutes so they can. A node that is *offline* during the change (or one installed without verifying/pinning the panel cert) must be re-pointed by hand: set `panel.url` in `/etc/swg-agent/config.json` (bare-metal) or `PANEL_URL` in `.env` (docker) to the new address, then restart `swg-noded` / recreate the container; on NixOS, set `services.swg-node.panelUrl` in the node's configuration.nix, run `nixos-rebuild switch` and restart `swg-noded`.":
    "*Ноды перейдут сами.* После сохранения те, что на связи, узнают новый адрес при следующей синхронизации и перейдут — старый адрес держится ещё около 3 минут, чтобы они успели. Нода, который был *офлайн* во время смены (или ставился без проверки и закрепления сертификата панели), придётся перенастроить руками: пропишите `panel.url` в `/etc/swg-agent/config.json` (без Docker) или `PANEL_URL` в `.env` (Docker) и перезапустите `swg-noded` либо пересоздайте контейнер; на NixOS задайте `services.swg-node.panelUrl` в configuration.nix ноды, выполните `nixos-rebuild switch` и перезапустите `swg-noded`.",
  "Reverse-proxy config for the panel (nginx) — full `server { }` for the values above":
    "Конфиг прокси для панели (nginx) — готовый `server { }` под значения выше",
  "Built from the domain, external port, path (from the Public URL) and the internal listen address above. Point `ssl_certificate` at your real cert, then `nginx -t && systemctl reload nginx`.":
    "Собран из домена, внешнего порта, пути (из публичного адреса) и внутреннего адреса выше. Укажите в `ssl_certificate` свой сертификат, затем `nginx -t && systemctl reload nginx`.",
  "*Behind a reverse proxy.* Point your proxy at `{v1}` and make sure it serves this URL's path. swg-sub picks it up on Save — a path or domain change reloads it live (no downtime; existing links keep working during a grace), a host/port change restarts it. If the panel has no root helper, it saves and asks you to run `systemctl reload swg-sub`.":
    "*За обратным прокси.* Направьте прокси на `{v1}` и проверьте, что он отдаёт путь этого адреса. swg-sub подхватит настройки при сохранении: смена пути или домена перечитывается на лету (без простоя, старые ссылки какое-то время ещё работают), смена хоста или порта — с перезапуском. Если у панели нет прав root, она сохранит и попросит выполнить `systemctl reload swg-sub`.",
  "Reverse-proxy config for the subscription page (nginx) — full `server { }` for the values above":
    "Конфиг прокси для страницы подписки (nginx) — готовый `server { }` под значения выше",
  "If swg-sub shares the panel's domain, merge its `location` into that server block instead of a second one — then reload nginx.":
    "Если swg-sub живёт на домене панели, перенесите его `location` в тот же server-блок вместо второго — и перечитайте конфиг nginx.",
  "Set up your *Encryption Vault* first in {v1} — each server's interface key is sealed under it.":
    "Сначала настройте *хранилище ключей* в {v1} — ключ интерфейса каждого сервера запечатан им.",
  "Set up once. Confirm your panel password — an encryption key is generated in your browser and shown once; the server only ever stores it wrapped, so it can't read your clients' private keys.":
    "Настраивается один раз. Подтвердите пароль панели — ключ шифрования создастся в браузере и покажется один раз; сервер хранит только его в обёртке и не может прочитать приватные ключи клиентов.",
  "*Reset drops all stored encrypted configs and invalidates every subscription URL.* You'll set up a new encryption key afterwards, then re-issue affected devices. Type *RESET* to confirm.":
    "*Сброс удалит все зашифрованные конфиги и обесценит все ссылки на подписки.* Дальше вы заведёте новый ключ шифрования и перевыпустите затронутые устройства. Для подтверждения введите *RESET*.",
  "Encrypted {v1} of {v2} · purged {v3} plaintext": "Зашифровано {v1} из {v2} · вычищено {v3} в открытом виде",
  " +{n} more": " и ещё {n}",
  "Every assigned device with a stored key is encrypted.": "Все устройства с владельцем и сохранённым ключом зашифрованы.",
  "Applying can take up to a minute — the nodes reconfigure and re-pull their lists. This stays open until it finishes.":
    "Применение может занять до минуты — ноды перенастраиваются и заново тянут списки. Окно закроется по завершении.",
  "Reset this node's smart routing — clear just the learned IPs, or wipe + rebuild + re-pull every list. Use it to recover a stuck node.":
    "Сброс умной маршрутизации на этой ноде: очистить только выученные адреса или стереть, собрать заново и перетянуть все списки. Помогает расклинить ноду.",
  "{v1} currently runs on {v2}": "{v1} сейчас работает: {v2}",
  "Node": "Нода",
  "Every mode matches by destination *IP* first (GeoIP / ASN / your IP lists) — that layer is *always on* and carries all traffic, including calls, UDP and QUIC. The choice adds an optional *host (domain)* matching layer on top: none, via the node's *DNS*, or read from the *TLS handshake*. Traffic always stays in-kernel in any mode including *{v1}* (no userspace proxy). Changing it reconfigures {v2} and changes which lists its interfaces can use.":
    "Любой режим сначала смотрит на *IP* назначения (GeoIP, ASN, ваши списки адресов) — этот слой *всегда включён* и ведёт весь трафик, включая звонки, UDP и QUIC. Выбор добавляет сверху необязательный слой по *домену*: никак, через *DNS* ноды или чтением *рукопожатия TLS*. Трафик в любом режиме, включая *{v1}*, остаётся в ядре (без прокси в пользовательском пространстве). Смена режима перенастроит {v2} и изменит, какие списки доступны его интерфейсам.",
  "the node": "нода",
  "*Reset routing* recovers a stuck node — clear just the learned IPs, or wipe + rebuild + re-pull everything.":
    "*Сброс маршрутизации* расклинивает ноду: очистить только выученные адреса или стереть, собрать заново и перетянуть всё.",
  "Large lists are memory-hungry — every enabled list is loaded into RAM on *each* entry node that uses it, roughly *130 MB per 1M domains*. Keep your smallest node's memory in mind before turning on big lists.":
    "Большие списки едят память — каждый включённый список грузится в RAM на *каждой* входной ноде, где он нужен, примерно *130 МБ на 1 млн доменов*. Оглядывайтесь на самую слабую ноду, прежде чем включать большие списки.",
  "Untitled list": "Список без имени",
  "src|Custom": "Свой",
  "{v1} matched by domain name — needs Force-DNS or SNI mode.":
    "{v1} по имени домена — нужен режим Force-DNS или SNI.",
  "Greyed rows are Host-only — this node is IP-only, so they can't match here. The pull stays remembered; switch to Force-DNS or SNI to activate them.":
    "Серые строки работают только по домену, а эта нода — только по IP, поэтому здесь они не сработают. Выбор запомнится; переключите ноду на Force-DNS или SNI, чтобы включить их.",
  "no lists yet — add one →": "списков пока нет — добавьте →",
  "drop ads, malware, adult, threat IPs — by domain or IP":
    "режем рекламу, вирусы, 18+, опасные адреса — по домену или IP",
  "{v1} matched by IP address — works in every mode.": "{v1} по IP-адресу — работает в любом режиме.",
  "{v1} matched by domain name — *{v2}* drops what a blocked name resolves to, unless an allowed site uses the same address; *Hybrid-SNI* refuses each connection to a blocked name. IP-only and Kernel-SNI skip domain lists.":
    "{v1} по имени домена — *{v2}* отбрасывает адреса, в которые разрешается заблокированное имя, если на том же адресе нет разрешённого сайта; *Hybrid-SNI* отказывает каждому соединению с заблокированным именем. Режимы «только IP» и Kernel-SNI доменные списки пропускают.",
  "{v1} a domain list can't enforce on an IP-only or Kernel-SNI node — it's skipped, never pushed. Switch that node to Force-DNS / Hybrid-SNI, or add an IP list.":
    "{v1} доменный список не работает на ноде с режимом «только IP» или Kernel-SNI — его просто пропускают и не отправляют. Переключите ноду на Force-DNS или Hybrid-SNI либо добавьте список адресов.",
  "Not available": "Недоступно",
  "Turn proxies are off.": "Turn-прокси выключены.",
  "Creation buttons and the turn-proxy sections are hidden across the panel. Deployed proxies keep running — they're just not shown here.":
    "Кнопки создания и разделы turn-прокси скрыты по всей панели. Уже развёрнутые прокси работают — их просто не видно.",
  "not yet used": "не используется",
  "Check every deployed proxy's fork for a newer release now, and update the ones that are behind":
    "Проверить сейчас у всех развёрнутых прокси, нет ли свежих выпусков, и обновить отставшие",
  "Whether any client app's config/link schema changed upstream on GitHub since we curated it — fetches each app's source file and flags drift per app to review.":
    "Не изменилась ли на GitHub схема конфигов и ссылок клиентских приложений с тех пор, как мы её описали — тянет исходник каждого приложения и помечает расхождения.",
  "Fetch each client app's schema source from GitHub and flag the ones whose upstream changed":
    "Забрать с GitHub исходники схем клиентских приложений и отметить изменившиеся",
  "Downloading…": "Скачивается…",
  "The broadest GeoSite + GeoIP set — per-service domain and country IP rules, tracking upstream Clash data.":
    "Самый широкий набор GeoSite + GeoIP — правила по сервисам и странам, вслед за данными Clash.",
  "Community-curated per-service domain sets — well-maintained, the source many routing rules build on.":
    "Наборы доменов по сервисам от сообщества — аккуратно ведутся, на них строят многие правила.",
  "Release-built GeoIP — country and service IP ranges in clean CIDR text, a solid IP-tier companion.":
    "GeoIP из релизов — диапазоны стран и сервисов чистым CIDR, надёжное дополнение по IP.",
  "Russia-focused domain and IP lists for anti-censorship routing — blocked services and their networks.":
    "Списки доменов и адресов с фокусом на Россию для обхода блокировок — закрытые сервисы и их сети.",
  "600+ per-app rule sets — a dedicated list for almost any single service, some with IP variants.":
    "600+ наборов правил по приложениям — отдельный список почти на любой сервис, часть с адресами.",
  "Built-in recommended presets for common services — panel-maintained, ready to route.":
    "Встроенные готовые наборы для популярных сервисов — ведёт панель, можно сразу маршрутизировать.",
  "A long-running, hand-curated ads + trackers list — small but very low false-positive.":
    "Давний список рекламы и трекеров, собранный вручную — небольшой, но почти без ложных срабатываний.",
  "A well-made combined ads + tracking + malware list in two strengths (Lite / Xtra).":
    "Добротный сводный список рекламы, слежки и вредоносного в двух уровнях (Lite / Xtra).",
  "Academic categorised lists — the only maintained source with a Gaming category (CC BY-SA, attribute).":
    "Академические списки по категориям — единственный живой источник с категорией игр (CC BY-SA, укажите авторство).",
  "Curated threat-IP feeds — attackers, C2 and abuse sources, rebuilt daily. Level 1 is the low-false-positive safe default.":
    "Отобранные ленты опасных адресов — атакующие, C2 и источники злоупотреблений, обновляются ежедневно. Уровень 1 — безопасный вариант по умолчанию.",
  "Every Tor network exit relay — the official bulk list, refreshed hourly.":
    "Все выходные узлы сети Tor — официальный полный список, обновление раз в час.",
  "Fresh phishing domains from PhishTank / OpenPhish. Licensed CC BY-NC — non-commercial use only.":
    "Свежие фишинговые домены из PhishTank / OpenPhish. Лицензия CC BY-NC — только некоммерческое использование.",
  "One heavily-curated all-in-one list tuned for very few false positives — NOT split by category. Pick Big (ads + malware + phishing + tracking, in one) or the separate NSFW list.":
    "Один тщательно отобранный список «всё в одном» с минимумом ложных срабатываний — БЕЗ деления на категории. Возьмите Big (реклама + вредоносное + фишинг + слежка вместе) или отдельный список NSFW.",
  "Phishing sites from the warning list of Poland's CERT Polska. Free for any use, also commercial.":
    "Фишинговые сайты из списка предупреждений польской CERT Polska. Можно использовать в любых целях, в том числе коммерческих.",
  "Public-domain, per-category domain lists — one clean file each for ads, malware, gambling and more (Unlicense). Not updated since July 2026.":
    "Общественное достояние, списки доменов по категориям — по одному чистому файлу на рекламу, вредоносное, азартные игры и прочее (Unlicense). Не обновляется с июля 2026 года.",
  "The most popular unified hosts list (ads + malware) plus a few bolt-on category variants.":
    "Самый популярный сводный hosts-список (реклама + вредоносное) плюс несколько дополнений по категориям.",
  "The reference DNS blocklist — ads, tracking, malware and phishing, refreshed several times a day (GPL-3.0).":
    "Эталонный DNS-блоклист — реклама, слежка, вредоносное и фишинг, обновляется несколько раз в день (GPL-3.0).",
  "Your own IP / domain lists — turn off to hide the Custom lists section in routing.":
    "Ваши списки адресов и доменов — выключите, чтобы скрыть раздел своих списков в маршрутизации.",
  "Re-fetch every routed list from its provider now (updates the panel; nodes pull the changes on their schedule)":
    "Подтянуть все маршрутные списки у провайдеров (обновится панель; ноды подтянут изменения по расписанию)",
  "Interface colours": "Цвета интерфейсов",
  "The colour each protocol's tags take everywhere — a value per theme. Hover a swatch to preview it.":
    "Каким цветом метки каждого протокола показываются в панели. Наведите на образец для примерки к светлому и тёмному стилю.",
  "Applied when creating a new interface — you can still override per interface.":
    "Подставляется при создании интерфейса — у каждого можно задать своё.",
  "Backup each server's interface key so a wiped / rebuilt node restores its interfaces with their original identities.":
    "Хранить копию ключа интерфейса каждого сервера, чтобы после чистки или пересборки интерфейсы вернулись с прежними ключами.",
  "This panel has no login configured — changes are disabled.": "У панели не настроен вход — изменения недоступны.",
  "Subscriptions are on and need encrypted config storage. Turn {v1} off first, or keep encrypted storage on — saving this as-is will be rejected.":
    "Подписки включены и требуют шифрованного хранения конфигов. Сначала выключите {v1} или оставьте шифрование включённым — иначе сохранение отклонят.",
  "An encryption key held only by you (independent of your login password) protects stored client configs so the server can't read the private keys, and unlocks a device's QR any time you're signed in. The same key powers subscriptions when you turn them on.":
    "Ключ шифрования есть только у вас (он не связан с паролем входа): он закрывает сохранённые конфиги клиентов (чтобы сервер не читал приватные ключи), и позволяет открывать QR устройства не только при создании. На нём же работают подписки, если их включить.",
  "Subscriptions serve the encrypted config blobs — turn on *Keep encrypted configs* in {v1} first.":
    "Подписки отдают зашифрованные конфиги — сначала включите *Хранить шифрованные конфиги* в {v1}.",
  "Auto-generate subscription links for new users": "Сразу выдавать ссылку на подписку новым пользователям",
  "Not set": "Не задано",
  "The subscription page's URL, listen address and certificate are configured in {v1}.":
    "Адрес страницы подписки, порт и сертификат настраиваются в {v1}.",
  "Subscriptions reuse the same encryption key that protects your stored client configs — set it up under {v1}. No separate key.":
    "Подписки работают на том же ключе, что закрывает сохранённые конфиги клиентов — заведите его в {v1}. Отдельного ключа нет.",
  "sample|Button": "Кнопка",
  "How long the panel waits before treating things as stale — in seconds.":
    "Через сколько секунд панель считает данные устаревшими.",
  "How many rows the Overview's ranked lists show (1–50).":
    "Сколько строк показывать в рейтингах на «Обзоре» (1–50).",
  "All settings saved": "Все настройки сохранены",
  "Overrides for *{v1}* — blank inherits the default. Changing the subnet or prefix re-provisions this node's links on Save (it briefly drops off the mesh while the nodes linked to it reconnect with the new config). A link's type and AWG params are set on its card under Node connections.":
    "Параметры для *{v1}* — пустое поле берёт значение по умолчанию. Смена подсети или префикса пересоберёт подключения этой ноды при сохранении (она ненадолго выпадет из сети, пока соседи переподключаются с новыми настройками). Тип линка и его параметры AWG задаются на его карточке в «Связях ноды».",
  "Ingress address": "Адрес входа",
  "— what other nodes and clients dial to reach this node": "— по нему к этой ноде подключаются и другие ноды, и клиенты",
  "Hostname or IP — e.g. node.example.com": "Имя хоста или IP — например node.example.com",
  "(auto)": "(авто)",
  "Both ends of this link use these. A blank cell takes the fleet's default in Settings → Mesh, else a fresh value when the link is rebuilt.":
    "Их используют оба конца этого линка. Пустое поле берёт значение флота по умолчанию из «Настройки → Меш», а без него — новое значение при пересборке линка.",
  "Configure a panel login first.": "Сначала настройте вход в панель.",
  "Sign-in requires a code from your authenticator app. Keep your recovery codes somewhere safe in case you lose the device.":
    "Для входа нужен код из приложения-аутентификатора. Сохраните запасные коды в надёжном месте на случай потери устройства.",
  "Scan this with your authenticator app, then enter the 6-digit code it shows to confirm.":
    "Отсканируйте это приложением-аутентификатором и введите показанный им код из 6 цифр.",
  "QR unavailable": "QR недоступен",
  "Confirm with your password and a current code to turn two-factor off.":
    "Чтобы выключить двухфакторный вход, подтвердите паролем и текущим кодом.",

  // ── strings that were interleaved with interpolations (see i18n-extract --mixed) ──
  "peak {v1}": "пик {v1}",
  "Device {n}": "Устройство {n}",
  "tag|disabled": "выключен",
  "Showing {n} of {total} — the rest come across on adopt.":
    "Показано {n} из {total} — остальные придут при подключении.",
  "Currently {v1}": "Сейчас {v1}",
  "What clients dial · currently {v1}": "Куда стучатся клиенты · сейчас {v1}",
  "System {v1}": "Системный {v1}",
  "Applied to the node (currently {v1})": "Применится на ноде (сейчас {v1})",
  "Rebuild this link under a new interface name — for a name, address or port that clashes with something else on that server": "Пересобрать этот линк под новым именем интерфейса — если имя, адрес или порт конфликтуют с чем-то ещё на этом сервере",
  "Kernel": "Ядро",
  "Architecture": "Архитектура",
  "Rebuild links": "Пересобрать линки",
  "Re-provision now": "Пересобрать сейчас",
  "Rebuilds this node's links under new interface names, with the settings above. Use it when a link won't come up — a name, address or port clashing with something else on that server. It cannot help two nodes that share one machine: their link is a single interface name that would have to exist twice there.": "Пересобирает линки этой ноды под новыми именами интерфейсов, с настройками выше. Пригодится, когда линк не поднимается: имя, адрес или порт конфликтуют с чем-то ещё на этом сервере. Двум нодам на одной машине это не поможет — их линк это одно имя интерфейса, которое должно было бы существовать там дважды.",
  "Rebuilding this node's mesh links…": "Пересобираем линки этой ноды…",
  "Couldn't re-provision the mesh links.": "Не удалось пересобрать линки.",
  "Set a public base URL in {v1} to build the link.": "Задайте публичный адрес в {v1}, чтобы собрать ссылку.",
  "Which {v1} proxy": "Какой прокси {v1}",
  "Not available with {v1}": "Не работает с {v1}",
  // budget-ok: empty-state prose in its own block — it wraps, nothing beside it to overlap
  "{v1} on this node": "{v1} на этой ноде",
  "the node is creating it…": "нода создаёт его…",
  "the node is adding it…": "нода добавляет его…",
  "{n} saturated": "{n} под нагрузкой",
  "idle {n}%": "простой {n}%",
  "{v1} to fix": "{v1} — решить",
  "loading {v1} history…": "загружаем историю за {v1}…",
  "volume over the {v1}": "объём за {v1}",
  "avg over the {v1}": "среднее за {v1}",
  "live rates": "сейчас",
  " · no history yet for this range": " · истории за этот период пока нет",
  "{v1} here": "{v1} здесь",
  "{v1} total": "{v1} всего",
  "Orphan devices {n}": "Чужих устройств {n}",
  "{n} Online": "{n} в сети",
  "created {v1}": "создан {v1}",
  " · last used {v1}": " · использован {v1}",
  " · never used": " · не в ходу",
  "{v1} to apply:": "{v1} к применению:",
  "Not offered on {v1} — those users get no card for this server":
    "Не предлагается на {v1} — этим пользователям карточка сервера не покажется",
  "No {v1} app for {v2} yet": "{v1} для {v2} пока нет",
  "{v1} — mesh": "{v1} — меш",
  "{v1} — outbound addresses": "{v1} — исходящие адреса",
  "Connections · {n}": "Подключения · {n}",
  "On this date the device stops working (it reappears if you extend it).":
    "В этот день устройство перестанет работать (продлите — и оно вернётся).",
  " Can't be later than the subscription's expiry ({v1}).": " Не позже окончания подписки ({v1}).",
  "The client's private key isn't available, so DNS / MTU / routing can't be rebuilt":
    "Приватного ключа клиента нет, поэтому DNS, MTU и маршруты пересобрать нельзя",
  " (enable store_configs, or edit right after creating)":
    " (включите store_configs или правьте сразу после создания)",
  ". Title and address can still change.": ". Имя и адрес менять можно.",
  "Clean removal: flag the node, then run the uninstall command on the server. The node keeps serving its {v1} until it confirms, then drops itself from the panel.":
    "Чистое удаление: пометьте сервер, затем выполните на нём команду удаления. До подтверждения он продолжит обслуживать свои {v1}, потом сам исчезнет из панели.",
  "+{n} more in Settings": "ещё {n} в настройках",
  "{v1} is WireGuard-only — AmneziaWG interfaces are hidden.":
    "{v1} работает только с WireGuard — интерфейсы AmneziaWG скрыты.",
  " offered to {v1} users": " для пользователей {v1}",
  "Choose the {v1} app": "Приложение для {v1}",
  "No {v1} client app yet.": "Клиента для {v1} пока нет.",
  "This server isn't offered on {v1} — those users won't see a card for it, so there's nothing to configure. Pick an app above to start offering it again.":
    "Этот сервер не предлагается на {v1} — карточки не будет, настраивать нечего. Выберите приложение выше, чтобы снова его предлагать.",
  "{v1} has no settings the panel can preset — its options are set in the app itself.":
    "У {v1} нет настроек, которые может задать панель — они настраиваются в самом приложении.",
  "view change → {v1}": "что изменилось → {v1}",
  "Add {v1}": "Новое {v1}",
  "Remove {v1}": "Убрать {v1}",
  "Not deployed on any node yet — version & rollback appear once a {v1} server is running.":
    "Пока не развёрнут ни на одном сервере — версия и откат появятся, когда заработает {v1}.",
  "held · {v1}": "держим · {v1}",
  "Extra command-line flags for this {v1} server. It's self-contained — its real config lives per interface — so there's little here beyond advanced flags.":
    "Дополнительные флаги ExecStart для сервера {v1}. WDTT самодостаточен — его настройки живут в интерфейсах — так что здесь только тонкие флаги.",
  "All {v1}": "Все {v1}",
  "{v1} unmanaged orphan": "{v1} без владельца",
  "view all {n} connections →": "показать все подключения ({n}) →",

  // ── strings that lived in plain literals (see i18n-extract --literals) ──
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "couldn't save the vault": "не удалось сохранить хранилище",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "couldn't disable escrow": "не удалось выключить депонирование",
  "Unlock the Encryption Vault first.": "Сначала откройте хранилище ключей.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "couldn't enable escrow": "не удалось включить депонирование",
  "Unlock the vault first.": "Сначала откройте хранилище.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "No interface-key vault is set up.": "Хранилище ключей интерфейсов не настроено.",
  "No escrowed key is stored for this interface.": "Для этого интерфейса ключ не сохранён.",
  "The node hasn't reported its transport key yet — try again in a few seconds.":
    "Нода ещё не прислал транспортный ключ — повторите через несколько секунд.",
  "No escrowed identity is stored for this WDTT server.": "Для этого сервера WDTT ключ не сохранён.",
  "Config encryption isn't set up yet.": "Шифрование конфигов ещё не настроено.",
  "That password didn't unlock the Encryption Vault.": "Этот пароль не открыл хранилище ключей.",
  "That doesn't look like an encryption key.": "Это не похоже на ключ шифрования.",
  "That key doesn't match this panel's Encryption Vault.": "Ключ не подходит к хранилищу этой панели.",
  "couldn't enable the subscription": "не удалось включить подписку",
  "Unlock the Subscription Key first.": "Сначала откройте ключ подписок.",
  "couldn't rotate the URL": "не удалось сменить ссылку",
  "couldn't store the subscription config": "не удалось сохранить конфиг подписки",
  "This device's config is stored encrypted — only you can read it, with your encryption key. Unlock the key to publish this device now, so its QR appears on the user's subscription page and stays re-viewable in the panel later.":
    "Конфиг устройства хранится зашифрованным — прочитать его можете только вы своим ключом. Откройте ключ, чтобы опубликовать устройство сейчас: его QR появится на странице подписки и останется доступен в панели.",
  "the device is created and works right away, but its config isn't published — its QR won't appear on the subscription page. You can still save it by unlocking the key in this browser tab before you reload; after a reload the key is gone from the browser (it was never on the server) and you'd have to rekey the device to re-issue it.":
    "устройство создастся и сразу заработает, но его конфиг не опубликуется — QR на странице подписки не появится. Ещё можно всё сохранить, открыв ключ в этой вкладке до перезагрузки страницы; после перезагрузки ключа в браузере не останется (на сервере его и не было), и устройство придётся перевыпускать со сменой ключей.",
  "This user is subscribed, and this change left a device whose config isn't published yet. Unlock your encryption key to publish it now, so the device's QR appears on their subscription page.":
    "У пользователя есть подписка, а после этой правки конфиг одного устройства остался неопубликованным. Откройте ключ шифрования, чтобы опубликовать его и показать QR на странице подписки.",
  "the device works right away, but it shows “Not ready yet” (an empty QR) on the user's subscription page. Unlock the key in this browser tab before you reload and it publishes automatically; after a reload you'd have to rekey the device to re-issue it.":
    "устройство сразу заработает, но на странице подписки будет значиться «Ещё не готово» с пустым QR. Откройте ключ в этой вкладке до перезагрузки — он опубликуется сам; после перезагрузки устройство придётся перевыпускать со сменой ключей.",
  "WDTT · not running": "WDTT · не запущен",
  "Interface ignored — listed in Settings → Interfaces.": "Интерфейс скрыт — он в «Настройках → Интерфейсы».",
  "Interface un-ignored — back as an adoption candidate.": "Интерфейс возвращён в кандидаты на подключение.",
  "The DTLS port is required.": "Нужен порт DTLS.",
  "The internal WG port is required.": "Нужен внутренний порт WG.",
  "The DTLS port and internal WG port must differ.": "Порты DTLS и внутренний WG должны различаться.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Adopt failed": "Не удалось принять",
  "No WDTT forks are enabled in Settings → Turn proxies":
    "В «Настройках → Turn-прокси» не включена ни одна сборка WDTT",
  "Not running, so its ports and subnet can't be read from the server — set them here.":
    "Не запущен, поэтому порты и подсеть с сервера не считать — задайте их здесь.",
  "Pick the fork this install is": "Укажите, что это за сборка",
  "The node found this server but not its identity (wg-keys.dat), so adopting would mint a new key and break every client. Ignore it instead, or restore its config directory first.":
    "Сервер нашёлся, а его ключи (wg-keys.dat) — нет, поэтому при подключении выпустится новый ключ и все клиенты отвалятся. Лучше скройте его или сначала восстановите каталог с настройками.",
  "No WDTT server was found running on this interface, so there is no identity to take over. Start it and re-check, or adopt it as WireGuard/AmneziaWG.":
    "На этом интерфейсе не найден работающий сервер WDTT, перенимать нечего. Запустите его и проверьте снова либо подключите интерфейс как WireGuard/AmneziaWG.",
  "Managed as a WDTT server — the panel rebuilds it with our patched fork over its existing identity.":
    "Ведём как сервер WDTT — панель пересоберёт его нашей сборкой поверх существующих ключей.",
  "Managed as AmneziaWG (obfuscated) — set its parameters below, or leave blank to keep the interface's existing ones.":
    "Ведём как AmneziaWG (с маскировкой) — задайте параметры ниже или оставьте пустыми, чтобы сохранить нынешние.",
  "Managed as plain WireGuard.": "Ведём как обычный WireGuard.",
  "keeping the interface's own": "оставляем как на интерфейсе",
  "Bounce this interface's service on the node": "Перезапустить службу этого интерфейса на ноде",
  "the interface is recreated and its devices are rekeyed, but their new configs are NOT captured — they can't be re-viewed or served on subscription pages, and you'd have to hand every client a fresh QR by other means. (Unlock later in this same tab before reloading and they're still saved; after a reload the new keys are gone for good.)":
    "интерфейс пересоздастся, ключи устройств сменятся, но новые конфиги НЕ сохранятся — их не посмотреть заново и не отдать на страницах подписки, каждому клиенту придётся передавать свежий QR другим путём. (Откроете ключ в этой же вкладке до перезагрузки — конфиги ещё сохранятся; после перезагрузки новые ключи потеряны навсегда.)",
  "Enter the absolute path to the server's config directory (the one holding wg-keys.dat).":
    "Укажите полный путь к каталогу настроек сервера (тому, где лежит wg-keys.dat).",
  "Enter the absolute path to the interface's .conf.": "Укажите полный путь к файлу .conf интерфейса.",
  "Enter the tunnel subnet as CIDR, e.g. 10.8.0.0/24.": "Укажите подсеть туннеля в виде CIDR, например 10.8.0.0/24.",
  "Internal WG port must be a number.": "Внутренний порт WG должен быть числом.",
  "Interface name is required (no spaces or /).": "Нужно имя интерфейса (без пробелов и «/»).",
  "Listen port must be a number.": "Порт должен быть числом.",
  "Request failed.": "Запрос не прошёл.",
  "Onboarding requested — applies on the node's next sync.":
    "Подключение запрошено — применится при следующей синхронизации.",
  "Interface creation requested — applies on the node's next sync.":
    "Интерфейс запрошен — создастся при следующей синхронизации.",
  "This subnet is already in use in the fleet": "Такая подсеть уже занята во флоте",
  "Taking over an interface already on the node": "Перенимаем интерфейс, который уже есть на ноде",
  "Create a new interface — switch on to take over one already on the node":
    "Создать новый интерфейс — включите, чтобы перенять существующий",
  "Failed to delete interface.": "Не удалось удалить интерфейс.",
  "No changes to save": "Нечего сохранять",
  "This end": "Эта сторона",
  "— (not dialed yet)": "— (ещё не звонили)",
  "Auto (default route)": "Авто (по умолчанию)",
  "Interface saved — starting…": "Интерфейс сохранён — запускаем…",
  "Interface saved.": "Интерфейс сохранён.",
  "The node's new server key is now the panel's key for this interface. Every client's existing config / QR for this interface has stopped working — re-issue and re-distribute the new QR codes / configs to them.":
    "Новый ключ сервера стал ключом панели для этого интерфейса. Все прежние конфиги и QR по нему больше не работают — перевыпустите их и раздайте заново.",
  "Accept the node's new key — you'll re-distribute every QR.":
    "Принять новый ключ ноды — QR придётся раздать заново.",
  "The node was re-created and no longer holds the original key, so Restore can't recover it — Adopt is the only option. You'll re-distribute every QR.":
    "Нода пересоздали, прежнего ключа на нём нет, поэтому восстановить его нечем — остаётся только принять новый. QR придётся раздать заново.",
  "AWG params": "Параметры AWG",
  "Subscription was blocked": "Подписка заблокирована",
  "Subscription is active": "Подписка активна",
  "Device was blocked": "Устройство заблокировано",
  "User was blocked": "Доступ закрыт",
  "Assign to…": "Назначить…",
  "Unassigned peer": "Устройство отвязано",
  "Unassigned device": "Устройство без пользователя",
  "Couldn't create the subscription link": "Не удалось создать ссылку на подписку",
  "Couldn't add the link": "Не удалось добавить ссылку",
  "Provider": "Провайдер",
  "Dion first. VK is the reserve.": "Сначала Dion. VK — запасной.",
  "VK first. Dion is the reserve when the server has a Dion room.": "Сначала VK. Dion — запасной, если у сервера есть комната Dion.",
  "The server's Dion sign-in has ended — calls go through VK.": "Вход Dion сервера закончился — звонки идут через VK.",
  "The server has no Dion account — calls go through VK.": "У сервера нет аккаунта Dion — звонки идут через VK.",
  "Being removed on the server…": "Убирается на сервере…",
  "Being handed to the server…": "Передаётся на сервер…",
  "None. The server joins calls as a guest — no account needed.": "Нет. Сервер входит в звонки гостем — аккаунт не нужен.",
  "None. The server does not use Dion.": "Нет. Dion сервер не использует.",
  "Not working: sign in again and give the new one.": "Не работает: войдите заново и дайте новый.",
  "The Dion sign-in has ended — give a new one. One sign-in, one server: the same sign-in on another server or in a browser ends this one.": "Вход Dion закончился — дайте новый. Один вход — один сервер: тот же вход на другом сервере или в браузере обрывает этот.",
  "in use: VK lets no guests in": "используется: VK не пускает гостей",
  "reserve, not in use": "запасной, не используется",
  "Working": "Работает",
  "Dion lets no guests in; the server tries again in an hour": "Dion не пускает гостей, сервер попробует снова через час",
  "Couldn't send it": "Не удалось отправить",
  "The server will remove the account with the node's next sync.": "Сервер уберёт аккаунт с ближайшей синхронизацией ноды.",
  "The account goes to the server with the node's next sync.": "Аккаунт уйдёт на сервер с ближайшей синхронизацией ноды.",
  "Server's VK account": "Аккаунт VK сервера",
  "Server's Dion account": "Аккаунт Dion сервера",
  "Replace…": "Заменить…",
  "Give…": "Задать…",
  "Last try: refused — «{v1}».": "Последняя попытка: отказ — «{v1}».",
  "The account before it still works.": "Работает прежний аккаунт.",
  "Remove the server's VK account?": "Убрать аккаунт VK сервера?",
  "Remove the server's Dion account?": "Убрать аккаунт Dion сервера?",
  "The server signs out of it with the node's next sync. The panel keeps no copy: to give it again, sign in again and paste it.": "Сервер выйдет из него с ближайшей синхронизацией ноды. У панели копии нет: чтобы передать его снова, войдите заново и вставьте вход.",
  "the sign-in must be text": "вход вставляется текстом",
  "Update this node first: its swg-noded cannot hand a server its account yet.": "Сначала обновите эту ноду: её swg-noded ещё не умеет передавать серверу аккаунт.",
  "The node has not reported this server yet — try again after its next sync.": "Нода ещё не сообщила об этом сервере — попробуйте после её следующей синхронизации.",
  "The two cookies on one line: vc-authentication-token=…; vc-refresh-token=…. How to get them: the (i) beside the name.": "Две cookie одной строкой: vc-authentication-token=…; vc-refresh-token=…. Как их взять — (i) у названия.",
  // the account's (i) (js/csqtt-guard.js CsqttAcctHow): csqttPanel's own words (fork card B, web_panel.rs), its browser path
  "How to get a VK account for the server": "Как получить аккаунт VK для сервера",
  "So the server can make its own Dion room and hand out Dion calls. Kept on the server, encrypted; the panel keeps none of it. One sign-in, one server.": "Нужен, чтобы сервер создал свою комнату Dion и раздавал звонки Dion. Хранится на сервере зашифрованным; панель его не хранит. Один вход — один сервер.",
  "How to get a Dion sign-in for the server": "Как получить вход в Dion для сервера",
  "A VK account for the server": "Аккаунт VK для сервера",
  "A Dion sign-in for the server": "Вход в Dion для сервера",
  "From a computer's browser.": "Из браузера на компьютере.",
  "Open vk.com in an ordinary browser window and sign in. Open the developer tools (F12) → Network, type login.vk.ru in the filter and reload the page. Pick any request to login.vk.ru and copy the value of Cookie from its request headers — paste that. Don't sign out of VK in this browser: signing out ends the server's sign-in too.": "Откройте vk.com в обычном окне браузера и войдите. Откройте инструменты разработчика (F12) → «Сеть», в фильтре наберите login.vk.ru и обновите страницу. Выберите любой запрос к login.vk.ru и скопируйте из заголовков запроса значение Cookie — его и вставьте. Не выходите из VK в этом браузере: выход обрывает и вход сервера.",
  "Which account?": "Какой аккаунт?",
  "Better a separate one, not your own: the server joins calls with it when VK lets no guests in. The address after the sign-in is full access to the account: never pass it on. A vk1.a.… token works too, if you already have one.": "Лучше отдельный, не ваш личный: сервер входит им в звонки, когда VK закрывает вход гостям. Адрес после входа — полный доступ к аккаунту: никому его не передавайте. Подойдёт и токен vk1.a.…, если он у вас уже есть.",
  // card vk-url (js/csqtt-guard.js): the VK sign-in csq-socks uses, its whole address pasted — csqttPanel's words (fork card p3-vk-url)
  "Through the VK sign-in — the easiest.": "Через вход VK — проще всего.",
  "VK sign-in": "вход VK",
  "Open the {link}, sign in with the account for the server and allow access (if your own VK is open in this browser, open the link in another browser). VK opens oauth.vk.ru/blank.html, asking you not to copy its address. Copy the whole address from the address bar — it starts with https://oauth.vk.ru/blank.html#access_token= — and paste it into the field. If the address has silent_token instead of access_token, open the VK sign-in again in the same browser.": "Откройте {link}, войдите аккаунтом для сервера и разрешите доступ (если в браузере открыт ваш личный VK — откройте ссылку в другом браузере). Откроется страница oauth.vk.ru/blank.html с просьбой не копировать адрес. Скопируйте весь адрес из адресной строки — он начинается с https://oauth.vk.ru/blank.html#access_token= — и вставьте его в поле. Если в адресе вместо access_token стоит silent_token, откройте вход VK ещё раз в том же браузере.",
  "Another way: a cookie from the browser.": "Другой способ: cookie из браузера.",
  "Open the {link}, sign in with the account for the server and allow access.": "Откройте {link}, войдите аккаунтом для сервера и разрешите доступ.",
  "VK opens a page asking you not to copy its address. Copy the whole address from the address bar and paste it here:": "Откроется страница VK с просьбой не копировать адрес. Скопируйте весь адрес из адресной строки и вставьте сюда:",
  "The address must start with https://oauth.vk.ru/blank.html#access_token=. If it has silent_token, open the VK sign-in again in the same browser. A vk1.a.… token or the Cookie header work too — other ways under the (i).": "Адрес должен начинаться с https://oauth.vk.ru/blank.html#access_token=. Если в нём silent_token, откройте вход VK ещё раз в том же браузере. Подойдут и токен vk1.a.…, и заголовок Cookie — другие способы под (i).",
  "VK gave an in-between address (silent_token), not one with access_token. Open the VK sign-in again in the same browser — the second time VK gives the right one.": "VK выдал промежуточный адрес (silent_token), а нужен адрес с access_token. Откройте вход VK ещё раз в том же браузере — во второй раз VK отдаст нужный.",
  "This is not a VK sign-in address. Copy the whole address from the address bar: it starts with https://oauth.vk.ru/blank.html#access_token=": "Это не адрес входа VK. Скопируйте весь адрес из адресной строки: он начинается с https://oauth.vk.ru/blank.html#access_token=",
  "The address holds no VK token. Copy the whole address from the address bar: it starts with https://oauth.vk.ru/blank.html#access_token=": "В адресе нет токена VK. Скопируйте весь адрес из адресной строки: он начинается с https://oauth.vk.ru/blank.html#access_token=",
  "This sign-in has a term, and a permanent one is needed: open the VK sign-in again — the address must hold expires_in=0.": "У этого входа есть срок, а нужен бессрочный: откройте вход VK ещё раз — нужен адрес, в котором стоит expires_in=0.",
  "Not working: VK says the account is deleted or banned (API 18). Sign in with another account.": "Не работает: VK пишет, что аккаунт удалён или заблокирован (API 18). Войдите другим аккаунтом.",
  "Not working: VK no longer takes this sign-in — the account signed out on all devices, changed its password or took the access back. Sign in again.": "Не работает: VK больше не принимает этот вход — из аккаунта вышли на всех устройствах, сменили пароль или убрали доступ. Войдите заново.",
  "Not working: VK asks to confirm the account (API 17) — sign in to vk.com with it and do what it asks, then sign in again.": "Не работает: VK просит подтвердить аккаунт (API 17) — войдите им на vk.com и сделайте, что он просит, затем войдите заново.",
  "VK asked for a captcha {v1} — the server will wait and try again; if it repeats, sign in to vk.com with this account": "VK попросил капчу {v1} — сервер подождёт и попробует снова; если повторяется, войдите этим аккаунтом на vk.com",
  "at {v1}": "в {v1}",
  "on {v1} at {v2}": "{v1} в {v2}",
  "Open dion.vc in a private window and sign in. Open the developer tools (F12) → Application → Cookies, copy vc-authentication-token (older sign-ins: vc-access-token) and vc-refresh-token, and paste them as one line: «vc-authentication-token=…; vc-refresh-token=…». Close the window without «Sign out».": "Откройте dion.vc в приватном окне и войдите. Откройте инструменты разработчика (F12) → «Приложение» → Cookies, скопируйте vc-authentication-token (у старых входов — vc-access-token) и vc-refresh-token и вставьте их одной строкой: «vc-authentication-token=…; vc-refresh-token=…». Закройте окно, не нажимая «Выйти».",
  "One sign-in, one server.": "Один вход — один сервер.",
  "The same sign-in in a browser or on another server ends this one. The server makes its Dion room itself.": "Тот же вход в браузере или на другом сервере обрывает этот. Комнату Dion сервер создаёт сам.",
  "Hand to the server": "Передать серверу",
  "The reserve for «From the server»: the server signs in with it when VK closes guest entry. Kept on the server, encrypted; the panel keeps none of it.": "Запасной путь для «С сервера»: сервер войдёт через этот аккаунт, если VK закроет вход гостям. Хранится на сервере зашифрованным; панель его не хранит.",
  "This server takes an account from csqtt 2.6 on.": "Этот сервер принимает аккаунт начиная с csqtt 2.6.",
  // the account door's refusals (swg-panel-server _csqtt_give_check / _csqtt_give; card calls) — shown as the sheet's toast
  "the sign-in must be one line": "вход вставляется одной строкой",
  "a VK token starts with vk1.a.": "токен VK начинается с vk1.a.",
  "paste a VK token (vk1.a.…) or the Cookie header of a VK sign-in": "вставьте токен VK (vk1.a.…) или заголовок Cookie входа в VK",
  "paste the two Dion cookies: vc-authentication-token=…; vc-refresh-token=…": "вставьте две cookie Dion: vc-authentication-token=…; vc-refresh-token=…",
  "unknown node or csqtt server": "нет такой ноды или сервера csqtt",
  "kind must be vk or dion": "вид — vk или dion",
  "prov must be vk or dion": "провайдер — vk или dion",
  "vk_hash must be a VK call link or its hash — a VK Teams or Dion link goes on the user": "vk_hash — ссылка на звонок VK или её хеш; ссылку VK Teams или Dion укажите у пользователя",
  // MRTT calls from the server (js/mrtt-calls.js, swg-panel-server _mcalls_*)
  "MRTT calls from the server are ready": "Звонки MRTT с сервера готовы",
  "MRTT calls from the server": "Звонки MRTT с сервера",
  "Calls from the server: these devices need the new MRTT link": "Звонки с сервера: этим устройствам нужна новая ссылка MRTT",
  "Set up MRTT calls from the server": "Настроены звонки MRTT с сервера",
  "Removed MRTT calls from the server": "Выключены звонки MRTT с сервера",
  "Gave the VK account for MRTT calls": "Передан аккаунт VK для звонков MRTT",
  "Removed the VK account for MRTT calls": "Убран аккаунт VK для звонков MRTT",
  "Calls from the server for a device": "Устройству — звонки с сервера",
  "Own calls for a device": "Устройству — свои звонки",
  "Calls as the server says for a device": "Устройству — звонки, как у сервера",
  "no VK account yet": "аккаунта VK ещё нет",
  "the program that makes the calls does not answer": "программа, которая делает звонки, не отвечает",
  "this version of MRTT refuses the request": "эта версия MRTT отклоняет запрос",
  "this node cannot reach VK": "эта нода не может связаться с VK",
  "VK does not take this sign-in any more — sign in again": "VK больше не принимает этот вход — войдите заново",
  "VK takes this sign-in only from the place it was made — sign in with cookies": "VK принимает этот вход только оттуда, где он сделан, — войдите через cookie",
  "VK did not give a call ({v1})": "VK не дал звонок ({v1})",
  "update this node first": "сначала обновите эту ноду",
  "this needs MRTT 2.6 or newer — update MRTT on this node": "нужен MRTT 2.6 или новее — обновите MRTT на этой ноде",
  "port 53 is taken by {v1} on this node": "порт 53 на этой ноде занят: {v1}",
  "port 53 is taken on this node": "порт 53 на этой ноде занят",
  "the DNS tunnel could not be downloaded: {v1}": "не удалось скачать DNS-туннель: {v1}",
  "a program did not start: {v1}": "программа не запустилась: {v1}",
  "the node could not set it up ({v1})": "нода не смогла это настроить ({v1})",
  "a program stopped: {v1}": "программа остановилась: {v1}",
  "a program stopped, the node starts it again": "программа остановилась, нода запускает её снова",
  "MRTT did not take this VK sign-in — try again": "MRTT не принял этот вход VK — попробуйте ещё раз",
  "no NS record for {v1} yet": "записи NS для {v1} пока нет",
  "{v1} is an alias (CNAME), and a name server's name must not be one": "{v1} — псевдоним (CNAME), а имя сервера имён не может им быть",
  "the NS record leads to {v1} ({v2}), not to this node": "запись NS ведёт на {v1} ({v2}), а не на эту ноду",
  "the NS record's name {v1} has no address": "у имени {v1} из записи NS нет адреса",
  "the record is right, but questions do not arrive: open port 53, UDP and TCP. After a new record, resolvers can take up to an hour": "запись верная, но запросы не доходят: откройте порт 53, UDP и TCP. Новую запись серверы DNS могут увидеть не сразу, до часа",
  "MRTT calls from the server: {v1} — after a switch to this node, devices that cannot connect: {v2}": "Звонки MRTT с сервера: {v1} — после переключения на эту ноду не подключатся устройства: {v2}",
  "MRTT calls from the server: {v1} — devices that cannot connect: {v2}": "Звонки MRTT с сервера: {v1} — не могут подключиться устройства: {v2}",
  "Calls: not a valid setting": "Звонки: неверная настройка",
  "Calls: at most {v1} exceptions": "Звонки: не больше {v1} исключений",
  "Set up calls from the server on this node first": "Сначала настройте звонки с сервера на этой ноде",
  "This changes how devices get their calls": "Это меняет, откуда устройства берут звонки",
  "Enter a name of at least three parts in Latin letters, like t.example.com. The MRTT app takes no domain like .рф": "Введите имя хотя бы из трёх частей латинскими буквами, например t.example.com. Домены вроде .рф приложение MRTT не принимает",
  "The links already given carry {v1}, so it cannot change. For another name turn this off and set it up again.": "В уже выданных ссылках записано имя {v1}, поэтому сменить его нельзя. Для другого имени выключите звонки с сервера и настройте заново.",
  "{v1} is the address of this panel or its subscription page — use a name of its own, like t.{v2}": "{v1} — адрес этой панели или её страницы подписки; возьмите отдельное имя, например t.{v2}",
  "the node is downloading the DNS tunnel": "нода скачивает туннель DNS",
  "this node cannot listen on port 53: {v1}": "нода не может занять порт 53: {v1}",
  "the domain of {v1} does not exist, or its name servers do not answer: check how the name is written": "домен имени {v1} не существует, или его серверы DNS не отвечают: проверьте, как написано имя",
  "MRTT did not take the new VK sign-in; the account before it goes on working": "MRTT не принял новый вход VK; прежний аккаунт продолжает работать",
  "This node has no MRTT server": "На этой ноде нет сервера MRTT",
  "Update this node first: its swg-noded cannot give calls yet.": "Сначала обновите эту ноду: её swg-noded ещё не умеет давать звонки.",
  "{v1} is the address of {v2} — use a name of its own, like t.{v1}": "{v1} — адрес сервера {v2}; возьмите отдельное имя, например t.{v1}",
  "{v1} is already used by {v2}": "{v1} уже занято: {v2}",
  "The panel could not make a certificate: the openssl program is needed": "Панель не смогла сделать сертификат: нужна программа openssl",
  "nothing is set up on this node": "на этой ноде ничего не настроено",
  "unknown device or MRTT server": "неизвестное устройство или сервер MRTT",
  "calls must be own, server or empty": "calls — own, server или пусто",
  "Own calls": "Свои звонки",
  "Stop connecting until they take the new link: {devices}.": "Не подключатся, пока не получат новую ссылку: {devices}.",
  "Switch to calls from the server: {devices}.": "Перейдут на звонки с сервера: {devices}.",
  "Stop connecting: {devices}.": "Перестанут подключаться: {devices}.",
  "Go back to their own calls: {devices}.": "Вернутся к своим звонкам: {devices}.",
  "Each of these people opens the subscription page again, adds the new MRTT link to the app and picks the new profile, or chooses “Свой аккаунт” in the app's settings under “Транспорт”.": "Каждый из этих людей заново открывает страницу подписки, добавляет в приложение новую ссылку MRTT и выбирает новый профиль, или выбирает «Свой аккаунт» в настройках приложения, в разделе «Транспорт».",
  "Each of these people opens the subscription page again, adds the new MRTT link to the app and picks the new profile; the old one can be deleted.": "Каждый из этих людей заново открывает страницу подписки, добавляет в приложение новую ссылку MRTT и выбирает новый профиль; старый можно удалить.",
  "Until then they stay on the calls they have now.": "До этого у них остаются нынешние звонки.",
  "They connect again once you give another account here.": "Они снова подключатся, когда вы передадите здесь другой аккаунт.",
  "To cut nobody off, first switch these devices to their own calls and turn this off later.": "Чтобы никого не отключить, сначала переведите эти устройства на свои звонки, а выключите позже.",
  "Turn off calls from the server?": "Выключить звонки с сервера?",
  "Save the change?": "Сохранить изменение?",
  "Nothing was changed.": "Ничего не изменено.",
  "Update this node first: its version cannot give calls yet.": "Сначала обновите эту ноду: её версия ещё не умеет давать звонки.",
  "Not set up on this node": "На этой ноде не настроены",
  "Ready on this node": "На этой ноде готовы",
  "Being checked…": "Проверяется…",
  "Calls from the server": "Звонки с сервера",
  "Setup": "Настройка",
  "Set up…": "Настроить…",
  "An MRTT app makes its own VK call to connect. With this the server makes it, with a VK account of its own, so the phone needs neither VK's site nor a sign-in there; it must still reach VK's call servers. You need a name in a domain you own and a separate VK account.": "Чтобы подключиться, приложение MRTT само создаёт звонок VK. Здесь его создаёт сервер, со своим аккаунтом VK, и телефону не нужны ни сайт VK, ни вход там; но до серверов звонков VK он должен доставать. Понадобятся имя в вашем домене и отдельный аккаунт VK.",
  "For everyone on this server": "Для всех на этом сервере",
  "Except the people below.": "Кроме людей ниже.",
  "A device's exception beats its user's, and a user's beats a group's; a person in two groups gets the upper one.": "Исключение устройства важнее исключения пользователя, а оно важнее группы; человеку из двух групп достаётся верхняя.",
  "Signed in, VK gives calls": "Вход выполнен, VK даёт звонки",
  "Signed in, being checked…": "Вход выполнен, проверяется…",
  "None yet": "Пока нет",
  "A separate account, not your own: VK may close it. Kept on the node, encrypted; the panel keeps none of it.": "Отдельный аккаунт, не ваш личный: VK может его закрыть. Хранится на ноде в зашифрованном виде; панель его не хранит.",
  "The new name is being checked.": "Новое имя проверяется.",
  "Saved. Now the record and the VK account.": "Сохранено. Теперь запись и аккаунт VK.",
  "Calls from the server are turned off.": "Звонки с сервера выключены.",
  "Calls from the server · {v1}": "Звонки с сервера · {v1}",
  "The node checks now.": "Нода проверяет.",
  "Check now": "Проверить",
  "Cannot connect until this is fixed: {devices}.": "Не подключатся, пока это не исправить: {devices}.",
  "the server's public address": "публичный адрес сервера",
  "Name for the calls": "Имя для звонков",
  "Add this where the domain is managed:": "Добавьте это там, где управляете доменом:",
  "A name inside a domain you own, used for nothing else. After you save it, the panel shows the record to add.": "Имя в вашем домене, которое больше ни для чего не нужно. После сохранения панель покажет, какую запись добавить.",
  "The links already given carry this name, so it stays. For another one turn this off and set it up again.": "Это имя записано в уже выданных ссылках и не меняется. Для другого выключите звонки с сервера и настройте заново.",
  "This docker node uses `bridge` networking — publish port 53 in the node's `docker-compose.yml` ({ports}) and `up -d`, or no question reaches it.":
    "Эта docker-нода работает в сети `bridge` — опубликуйте порт 53 в её `docker-compose.yml` ({ports}) и выполните `up -d`, иначе запросы до неё не дойдут.",
  "VK account": "Аккаунт VK",
  "VK account of the failover node {v1}": "Аккаунт VK резервной ноды {v1}",
  "Its own account, another one: one sign-in works on one server. Without it these devices cannot connect after a switch to that node.": "Свой, другой аккаунт: один вход работает на одном сервере. Без него эти устройства не подключатся после переключения на ту ноду.",
  "Checks": "Проверки",
  "Port 53: not checked yet": "Порт 53: ещё не проверен",
  "The DNS tunnel runs on port 53": "Туннель DNS работает на порту 53",
  "The record: not checked yet": "Запись: ещё не проверена",
  "The record leads here, and questions arrive": "Запись ведёт сюда, запросы доходят",
  "VK: not checked yet": "VK: ещё не проверен",
  "VK gives calls": "VK даёт звонки",
  "Devices can use it as soon as every check is green.": "Устройства смогут этим пользоваться, как только все проверки станут зелёными.",
  "Checked {v1}.": "Проверено {v1}.",
  "{v1}: calls from the server": "{v1}: звонки с сервера",
  "{v1}. After a switch to this node these cannot connect: {devices}": "{v1}. После переключения на эту ноду не подключатся: {devices}",
  "{v1}. Cannot connect: {devices}": "{v1}. Не могут подключиться: {devices}",
  "Set for the user, in the server's exceptions.": "Задано пользователю, в исключениях сервера.",
  "Set for the group {v1}, in the server's exceptions.": "Задано группе {v1}, в исключениях сервера.",
  "Saved. The link of this device follows.": "Сохранено. Ссылка этого устройства обновится.",
  "As the server says": "Как у сервера",
  "As the server says (now: {v1})": "Как у сервера (сейчас: {v1})",
  "This device gets them on {v1}: one MRTT server of a node can give a device its calls.": "Это устройство получает их на {v1}: звонки устройству может давать один сервер MRTT на ноде.",
  "A separate one, not your own: the server makes the calls of all these devices with it, and VK may close it. The address after the sign-in is full access to the account: never pass it on.": "Отдельный, не ваш личный: сервер создаёт с ним звонки для всех этих устройств, и VK может его закрыть. Адрес после входа — полный доступ к аккаунту: никому его не передавайте.",
  "Gave the server its VK account": "Передан аккаунт VK сервера",
  "Gave the server its Dion account": "Передан аккаунт Dion сервера",
  "Removed the server's VK account": "Убран аккаунт VK сервера",
  "Removed the server's Dion account": "Убран аккаунт Dion сервера",
  "Enter a call link.": "Введите ссылку на звонок.",
  "Expected a call link: VK, VK Teams or Dion, like {v1}": "Нужна ссылка на звонок: VK, VK Teams или Dion, например {v1}",
  "{v1} of these isn't a call link: VK, VK Teams (calls.myteam.mail.ru/join/…) or Dion (dion.vc/event/…).": "{v1} из них — не ссылка на звонок: VK, VK Teams (calls.myteam.mail.ru/join/…) или Dion (dion.vc/event/…).",
  "Paste VK, VK Teams or Dion links (or VK hashes) — one per line, or separated by commas or spaces": "Вставьте ссылки VK, VK Teams или Dion (или хеши VK) — по одной в строке, или через запятую или пробел",
  "Saved by an older version, this is not a call link — it is not handed out. Edit it or remove it.": "Сохранена старой версией, это не ссылка на звонок — её не раздают. Исправьте или удалите.",
  "Not a call link": "Не ссылка на звонок",
  "VK links are checked by a csqtt 2.6.1 server with a VK account, and there is none now. Mark a dead one yourself.": "Ссылки VK проверяет csqtt-сервер 2.6.1 с аккаунтом VK, сейчас такого нет. Нерабочую отметьте сами.",
  "Check this link: a csqtt server asks VK about it with its own account, nobody enters the call": "Проверить ссылку: csqtt-сервер спросит о ней VK своим аккаунтом, в звонок никто не заходит",
  "VK links are checked by a csqtt server with its own account.": "Ссылки VK проверяет csqtt-сервер своим аккаунтом.",
  "Check every live link now — dead ones are skipped; check a dead one on its own row": "Проверить сейчас каждую живую ссылку — мёртвые пропускаются; мёртвую проверьте в её строке",
  "New users will get {v1} of each kind.": "Новые пользователи получат {v1} каждого вида.",
  "This many of each kind the pool holds — VK, VK Teams, Dion — least-used first, when a user is created; fewer where the pool has fewer (0 = none). Existing users keep what they have.": "Столько ссылок каждого вида из пула — VK, VK Teams, Dion, — самые свободные первыми, когда создаётся пользователь; меньше, если в пуле меньше (0 — не давать). У кого уже есть, остаются свои.",
  "Shared call link pool": "Общий пул ссылок на звонки",
  "except VK links": "кроме ссылок VK",
  "Call links": "Ссылки на звонки",
  "— VK, VK Teams or Dion; for this user's connections that ride a call": "— VK, VK Teams или Dion; для подключений этого пользователя через звонок",
  "A VK, VK Teams or Dion link": "Ссылка VK, VK Teams или Dion",
  "Manage all of this user's call links (add more, set the first)": "Все ссылки на звонки этого пользователя: добавить, поставить первой",
  "Expected a call link: VK (https://vk.ru/call/join/…), VK Teams (https://calls.myteam.mail.ru/join/…) or Dion (https://dion.vc/event/…)": "Нужна ссылка на звонок: VK (https://vk.ru/call/join/…), VK Teams (https://calls.myteam.mail.ru/join/…) или Dion (https://dion.vc/event/…)",
  "VK goes to every app; VK Teams and Dion to the apps that read them.": "VK — во все приложения; VK Teams и Dion — в те, что их читают.",
  "One of the links isn't a call link.": "Одна из ссылок — не ссылка на звонок.",
  "Call links cleared.": "Ссылки на звонки удалены.",
  "Every link must be a call link: VK (https://vk.ru/call/join/…), VK Teams (https://calls.myteam.mail.ru/join/…) or Dion (https://dion.vc/event/…)": "Каждая ссылка — ссылка на звонок: VK (https://vk.ru/call/join/…), VK Teams (https://calls.myteam.mail.ru/join/…) или Dion (https://dion.vc/event/…)",
  "Each link is a call the user's connections go through. VK links go to every app; VK Teams and Dion links to the apps that read them. An app that takes one link takes the first of its kind — the star puts a link first.": "Каждая ссылка — звонок, через который идут подключения пользователя. Ссылки VK идут во все приложения; VK Teams и Dion — в те, что их читают. Приложение, которому нужна одна ссылка, берёт первую своего вида; ★ ставит ссылку первой.",
  "No VK call link here — this app won't take the connection without one. Pick another app, or set the panel's fallback link.": "Ссылки на звонок VK нет — это приложение без неё подключение не примет. Выберите другое приложение или задайте запасную ссылку панели.",
  "No VK call link on this user — this app won't take the connection without one. Add a VK link, or pick another app.": "У пользователя нет ссылки на звонок VK — это приложение без неё подключение не примет. Добавьте ссылку VK или выберите другое приложение.",
  "Couldn't save the VK links": "Не удалось сохранить ссылки VK",
  "Subscription expiry": "Срок действия подписки",
  "After this date the whole subscription counts as expired — its page shows “Expired” and its devices stop being served. Blank = never expires.":
    "После этой даты вся подписка считается истёкшей — на странице будет «Истекла», устройства перестанут отдаваться. Пусто — бессрочно.",
  "After this date just this device expires (its config stops working); the rest of the user's devices are unaffected. It can't be set later than the user's subscription expiry. Blank = follows the subscription.":
    "После этой даты истечёт срок действия только этого устройства (его конфиг перестанет работать), остальных это не коснётся. Дата не может быть позже окончания срока действия подписки. Пустая дата = срок действия как у подписки.",
  "Show config": "Конфиг",
  "Show QR": "QR",
  "Show link": "Ссылка",
  "Couldn't reach the panel just now, so this device's stored config could not be read. It has not been lost — try again in a moment.":
    "Сейчас не удалось связаться с панелью, поэтому сохранённый конфиг этого устройства прочитать не вышло. Он не потерян — попробуйте ещё раз через минуту.",
  "The node no longer reports interface {iface}, so this config can't be built.":
    "Нода больше не сообщает об интерфейсе {iface}, поэтому этот конфиг не собрать.",
  "No stored config — re-issue this device to enable its QR & download.":
    "Конфиг не сохранён — перевыпустите устройство, чтобы включить QR и загрузку.",
  "Config shown right after creation, or enable store_configs to keep it.":
    "Конфиг показывается сразу после создания; включите store_configs, чтобы он хранился.",
  "You have unsaved changes that will be lost. Leave without saving?":
    "Есть несохранённые изменения, они пропадут. Уйти без сохранения?",
  "Gemini (Google AI)": "Gemini (ИИ Google)",
  "Microsoft Copilot": "Microsoft Copilot",
  "Russia — all IPs": "Россия — все адреса",
  "All traffic (catch-all)": "Весь трафик (всё подряд)",
  "Perplexity AI": "Perplexity AI",
  "Russian Government": "Госсайты России",
  "Russian Banks": "Банки России",
  "Russian Social (VK / OK)": "Соцсети России (VK / OK)",
  "Google search, accounts & core services": "Поиск, аккаунты и основные службы Google",
  "YouTube video + its CDN": "Видео YouTube и его CDN",
  "Netflix streaming & app": "Netflix — видео и приложение",
  "Telegram messenger": "Мессенджер Telegram",
  "WhatsApp messenger": "Мессенджер WhatsApp",
  "ChatGPT & the OpenAI API": "ChatGPT и API OpenAI",
  "TikTok video": "Видео TikTok",
  "GitHub & its CDN": "GitHub и его CDN",
  "Spotify audio": "Музыка Spotify",
  "Twitch live streaming": "Трансляции Twitch",
  "Discord voice & chat": "Discord — голос и чат",
  "Cloudflare CDN / edge network": "CDN и пограничная сеть Cloudflare",
  "Yandex services": "Службы Яндекса",
  "Russian government sites": "Государственные сайты России",
  "Russian banks": "Российские банки",
  "Russian social (VK / OK)": "Российские соцсети (VK / OK)",
  "Claude & the Anthropic API": "Claude и API Anthropic",
  "Google Gemini AI — kept separate from the rest of Google":
    "Gemini от Google — отдельно от остальных служб Google",
  "Microsoft & GitHub Copilot": "Microsoft и GitHub Copilot",
  "Signal private messenger": "Защищённый мессенджер Signal",
  "The whole Russian IP space (GeoIP) — works in every mode":
    "Всё адресное пространство России (GeoIP) — работает в любом режиме",
  "Sites blocked inside Russia — comprehensive (~86k domains, heavy)":
    "Сайты, закрытые в России — полный список (~86 тыс. доменов, тяжёлый)",
  "News / media blocked inside Russia — light subset (~130)":
    "Новости и СМИ, закрытые в России — краткий список (~130)",
  "couldn't load — will retry": "не загрузилось — попробуем ещё",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Reset failed.": "Сбросить не удалось.",
  "Learned IPs cleared — the node forgets them and re-learns on its next sync.":
    "Выученные адреса очищены — нода забудет их и выучит заново при следующей синхронизации.",
  // budget-ok: a toast — its own bar, wraps
  "Routing reset queued — the node wipes, rebuilds and re-pulls on its next sync.":
    "Сброс маршрутизации поставлен в очередь — при следующей синхронизации нода всё сотрёт, соберёт и перетянет.",
  "DNS resolver": "DNS-резолвер",
  "SNI scanner": "Сканер SNI",
  "SNI parser": "Разбор SNI",
  // §6.7: the kernel scanner stops once a category's budget is full. The subject is «часть», singular, so
  // this reads correctly whether {v1} is one category or a list of them — and the tail's «не сопоставляется»
  // is the singular a quantifier phrase takes, right for «1 запись», «144 записи» and «256 записей» alike.
  // No budget number: see the comment at the call site — it stopped being one number.
  "{v1} matched only in part here — {v2} not matched":
    "{v1} — здесь сопоставляется лишь часть записей, {v2} не сопоставляется",
  // Hybrid SNI's own truncation (`sni_cap`). SEPARATE keys from the sibling above and not shared ones: that
  // sentence bakes «записей» into the Russian, and nothing was dropped here but text patterns. «сверх лимита
  // ноды» — the node's limit, not the interface's, because the node bounds its whole scan at once and this
  // count can be larger than anything one interface shows.
  //
  // The list goes LAST in both languages on purpose. Putting it in the middle forced the tail to agree with
  // whichever pattern happened to be last («не сопоставляется» vs «не сопоставляются»); after a colon it is
  // an enumeration and the verb agrees with nothing. {v1} is always a quantifier phrase («200 текстовых
  // шаблонов»), so «сверх лимита ноды» reads for 1, 2 and 200 alike.
  // «лимита ноды в {v2}» — «лимит в N» is the idiomatic Russian for "a limit of N", and it takes the bare
  // numeral, so {v2} needs no noun of its own and no agreement with {v1}'s «шаблонов».
  "{v1} past this node's limit of {v2} — no longer matched: {v3}":
    "{v1} сверх лимита ноды в {v2} — больше не сопоставляются: {v3}",
  // The same fact from a node too old to send the sample: the count is all there is, so it is all that is said.
  "{v1} past this node's limit of {v2}":
    "{v1} сверх лимита ноды в {v2}",
  // §12.1's per-interface cap, said when a badge is refused. «по тексту» keeps the distinction the count
  // rests on: a zone is a pattern too and is not counted — only the three kinds matched as text are.
  "{v1} is all one interface can match by text — remove one to add another, or use a list instead.":
    "{v1} — это всё, что один интерфейс может сопоставлять по тексту: удалите один, чтобы добавить другой, или используйте список.",
  // The other way an entry never becomes a rule: xt_string refuses a pattern over 128 bytes outright.
  // A VERB, not a short adjective, and for the same reason the sibling key above takes one: a quantifier
  // phrase governs a singular verb in Russian, so «не помещается» is right for «1 запись», «3 записи» and
  // «5 записей» alike — while «слишком длинны» agreed with none of them.
  "{v1} too long for this scanner to match — over {v2} characters":
    "{v1} не помещается в этот сканер — больше {v2} символов",
  "kernel SNI scanner unavailable — running userspace SNI parser":
    "ядерный сканер SNI недоступен — работает разбор SNI в пользовательском режиме",
  // Was a bare literal beside two translated sentences, so the Russian health line read
  // «Сканер SNI healthy». The i18n audit cannot see a string that never reached T().
  "healthy": "работает",
  "down — host routing degraded": "не работает — домены страдают",
  "OFF — routing stays fresh, no remembered IPs": "ВЫКЛ — маршруты свежие, адреса не запоминаются",
  // the node-wide torrent policy (Settings ▸ node ▸ Network ▸ Filters & abuse)
  "Torrents / P2P": "Торренты / P2P",
  "Torrents / P2P: {v1}": "Торренты / P2P: {v1}",
  "Torrents / P2P: {v1} — not in force on this node until it is updated": "Торренты / P2P: {v1} — на этой ноде не действует, пока её не обновят",
  "Block everywhere": "Блокировать везде",
  "Allow, only out this server's own address": "Разрешить, только через собственный адрес сервера",
  "Each interface decides": "Решает каждый интерфейс",
  "blocked": "блокируются",
  "this server's address only": "только через адрес сервера",
  "per interface": "по интерфейсам",
  "torrents → {v1}": "торренты → {v1}",
  "Torrent traffic is dropped on every way out of this server: its interfaces and traffic other nodes send out through it. A torrent program on the server itself is stopped only when its handshakes are unencrypted — an encrypted one gets through. Web browsing and video calls are not affected.":
    "Торрент-трафик отбрасывается на всех выходах сервера: с его интерфейсов и от других нод, выходящих через него. Торрент-программа на самом сервере блокируется, только когда её хендшейки не зашифрованы, — зашифрованная проходит. Сайты и видеозвонки не затрагиваются.",
  "Torrent traffic may leave only by this server's own address — never through an exit or another node. Everything else keeps its route.":
    "Торрент-трафик может выходить только через собственный адрес сервера — никогда через выход или другую ноду. Остальной трафик идёт своим маршрутом.",
  "Each interface's own Torrents / P2P choice applies — block, allow, or route. Traffic other nodes send out through this server, and programs running on it, are not checked.":
    "Действует выбор «Торренты / P2P» на каждом интерфейсе — блокировать, разрешить или направить. Трафик других нод, выходящий через этот сервер, и программы на нём не проверяются.",
  "This server can't read packet contents (its kernel or nft is too old), so torrents are recognised by their connection pattern only.":
    "Этот сервер не умеет читать содержимое пакетов (слишком старое ядро или nft), поэтому торренты узнаются только по характеру соединений.",
  // P3 — routing torrent traffic through an exit or another node
  "via {v1}": "через {v1}",
  "Route through {v1}": "Направлять через {v1}",
  "Route through node {v1}": "Направлять через ноду {v1}",
  "Torrent traffic may leave only through {v1}. If that way is down, torrent traffic is blocked — never sent out another way. Traffic other nodes send out through this server is blocked. A torrent program on the server itself is stopped only when its handshakes are unencrypted — an encrypted one gets through.":
    "Торрент-трафик может выходить только через {v1}. Если этот путь не работает, торрент-трафик блокируется — другим путём он не уходит. Трафик других нод, выходящий через этот сервер, блокируется. Торрент-программа на самом сервере блокируется, только когда её хендшейки не зашифрованы, — зашифрованная проходит.",
  "{v1} blocks torrent traffic that other nodes send it, so nothing routed there will get out. Set {v1} to allow it, or to let each interface decide.":
    "{v1} блокирует торрент-трафик, который ей присылают другие ноды, — направленное туда не выйдет. Разрешите его на {v1} или оставьте решать каждому интерфейсу.",
  "Through another node": "Через другую ноду",
  "There is no mesh link to {v1}.": "До {v1} нет меш-связи.",
  "{v1} is not reporting right now — torrent traffic sent there will not get out until it is back.": "{v1} сейчас не выходит на связь — торрент-трафик, отправленный туда, не выйдет, пока связь не вернётся.",
  "Chosen automatically: this is the default. An interface's own Torrents / P2P choice counts only when you pick “Each interface decides”.":
    "Выбрано автоматически: это значение по умолчанию. Выбор «Торренты / P2P» на интерфейсе действует, только если выбрать «Решает каждый интерфейс».",
  "the torrent route's way out is down — torrent traffic is blocked until it is back":
    "путь для торрентов сейчас не работает — пока он не восстановится, торрент-трафик блокируется",
  "torrents on {v1}: their route's way out is down — blocked until it is back":
    "торренты на {v1}: их путь сейчас не работает — пока он не восстановится, они блокируются",
  "Torrent route removed": "Маршрут для торрентов снят",
  "its exit or node is gone — torrent traffic is now blocked": "его выход или нода удалены — торрент-трафик теперь блокируется",
  "the torrent route is unavailable — torrent traffic is blocked until it is":
    "маршрут для торрентов недоступен — пока он не заработает, торрент-трафик блокируется",
  "torrents can only be routed to another node of this fleet": "торренты можно направить только на другую ноду этого флота",
  "torrents can only be routed through one of this node's exits": "торренты можно направить только через один из выходов этой ноды",
  "torrent policy must be one of: {v1}": "политика торрентов — одно из: {v1}",
  // each interface's own Torrents / P2P (IFACE-P2P-PICK, 1.8.11 S11)
  "Allow — not checked": "Разрешить — не проверять",
  "As the server — {v1}": "Как на сервере — {v1}",
  "Counts only when {v1}'s Torrents / P2P setting is “Each interface decides” — Settings ▸ Network ▸ Filters & abuse.":
    "Действует, только если в настройке «Торренты / P2P» у {v1} выбрано «Решает каждый интерфейс» — Настройки ▸ Сеть ▸ Фильтры и ограничения.",
  "Torrent traffic from this interface is dropped, whichever way it leaves.": "Торрент-трафик с этого интерфейса отбрасывается, каким бы путём он ни уходил.",
  "Torrent traffic from this interface is not checked — it follows the interface's own routing.":
    "Торрент-трафик с этого интерфейса не проверяется — он идёт по маршрутизации самого интерфейса.",
  "This interface follows the server's Torrents / P2P setting.": "Этот интерфейс следует настройке сервера «Торренты / P2P».",
  "Torrent traffic from this interface may leave only by this server's own address — never through an exit or another node. Everything else keeps its route.":
    "Торрент-трафик с этого интерфейса может выходить только через собственный адрес сервера — никогда через выход или другую ноду. Остальной трафик идёт своим маршрутом.",
  "Torrent traffic from this interface may leave only through {v1}. If that way is down, it is blocked — never sent out another way.":
    "Торрент-трафик с этого интерфейса может выходить только через {v1}. Если этот путь не работает, он блокируется — другим путём он не уходит.",
  "This exit carries TCP only — DHT and µTP can't pass it, so torrents find fewer other clients and download slower.":
    "Этот выход пропускает только TCP — DHT и µTP через него не проходят, поэтому торренты находят меньше участников и качают медленнее.",
  "the torrent choice must be direct, exit or dev": "выбор для торрентов — direct, exit или dev",
  "per-interface torrent choices need a node update — until then those interfaces' torrents are not checked":
    "для выбора торрентов на интерфейсах нужно обновить ноду — пока торренты на этих интерфейсах не проверяются",
  "torrents on {v1} have no way out (the route is unavailable) — blocked until it is":
    "у торрентов на {v1} нет пути наружу (маршрут недоступен) — пока он не появится, они блокируются",
  "the torrent policy needs a node update — until then torrents are blocked only on interfaces that have Torrents / P2P switched on":
    "для политики торрентов нужно обновить ноду — пока торренты блокируются только на интерфейсах, где включено «Торренты / P2P»",
  // the node could not load its torrent rules ({v1}: nft's own first error line, left in English)
  "the torrent policy is not in force on this node — its rules failed to load ({v1}); until they load, torrents are not blocked or routed as set":
    "политика торрентов не действует на этой ноде — её правила не загрузились ({v1}); пока они не загрузятся, торренты не блокируются и не направляются так, как задано",
  "the torrent policy is not in force on this node — its rules failed to load; until they load, torrents are not blocked or routed as set":
    "политика торрентов не действует на этой ноде — её правила не загрузились; пока они не загрузятся, торренты не блокируются и не направляются так, как задано",
  "Drop outbound mail on TCP :25 — stops spam being relayed through this exit.":
    "Резать исходящую почту на TCP :25 — через этот выход не пойдёт спам.",
  "Rate-limit outbound port-scans, brute-force and SYN-floods leaving this interface.":
    "Ограничивать исходящее с этого интерфейса: сканы портов, перебор паролей и SYN-потоки.",
  "Drop known cryptomining / Stratum-pool traffic.": "Резать трафик известных майнинг-пулов (Stratum).",
  "Drop QUIC / HTTP-3 (UDP :443) so connections fall back to TCP and stay inspectable.":
    "Резать QUIC и HTTP-3 (UDP :443), чтобы соединения падали на TCP и оставались разбираемыми.",
  "Drop DoH / DoT / DoQ so DNS can't slip past the tunnel's filtering. A client whose only resolver is encrypted stops resolving.":
    "Резать DoH, DoT и DoQ, чтобы DNS не проскакивал мимо фильтрации туннеля. Клиент, у которого есть только шифрованный резолвер, перестанет разрешать имена.",
  "Block WebRTC / STUN — prevents the client's real IP leaking around the tunnel.":
    "Закрыть WebRTC и STUN — настоящий адрес клиента не утечёт мимо туннеля.",
  "Matched by IP address — works in every mode.": "По IP-адресу — работает в любом режиме.",
  "Matched by domain name.": "По имени домена.",
  "No lists match.": "Списков не нашлось.",
  "Every available list is already added.": "Все доступные списки уже добавлены.",
  "Couldn't switch mode": "Не удалось сменить режим",
  "→ not found": "→ не найдено",
  "Auto (target node default)": "Авто (как на ноде назначения)",
  "Source IP on the target node that clients egress from.":
    "Адрес на ноде назначения, с которого клиенты выходят.",
  "Source IP clients egress from.": "Адрес, с которого клиенты выходят.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "IP-only mode routes by IP only — remove the domains ({list}), or switch this node to Force-DNS.":
    "Режим «только IP» ведёт трафик по адресам — уберите домены ({list}) или переключите ноду на Force-DNS.",
  "IP-only mode routes by IP only — remove the domain ({list}), or switch this node to Force-DNS.":
    "Режим «только IP» ведёт трафик по адресам — уберите домен ({list}) или переключите ноду на Force-DNS.",
  "Node is running a newer version than the panel — update the panel to catch up":
    "На ноде версия новее, чем у панели — обновите панель",
  "Update installs {ref}, not the latest release — this node was installed or last updated from it. Run its update once with SWG_REF=main to follow releases again.":
    "Обновление ставит {ref}, а не последний выпуск: из {ref} эту ноду установили или обновили в последний раз. Чтобы снова получать выпуски, один раз запустите её обновление с SWG_REF=main.",
  "from {ref}": "из {ref}",
  "Update installs {ref}, not the latest release — this host's updater (/usr/local/bin/swg-update) was installed or last updated from it. Run `sudo bash -c \"SWG_REF=main swg-update\"` once to follow releases again.":
    "Обновление ставит {ref}, а не последний выпуск: из {ref} установили или в последний раз обновили программу обновления этого хоста (/usr/local/bin/swg-update). Чтобы снова получать выпуски, один раз выполните `sudo bash -c \"SWG_REF=main swg-update\"`.",
  "Update runs this node's own update command (update_cmd in its agent config, /etc/swg-agent/config.json by default), not the release updater. Remove it there and restart swg-noded to follow releases again.":
    "Обновление запускает собственную команду этой ноды (update_cmd в её конфиге агента, по умолчанию /etc/swg-agent/config.json), а не обновление выпусками. Чтобы снова получать выпуски, удалите её оттуда и перезапустите swg-noded.",
  "own update command": "своя команда обновления",
  "Node settings": "Настройки ноды",
  "Bring this WDTT server back with its original identity — no user re-imports":
    "Вернуть сервер WDTT с прежними ключами — пользователям ничего не переносить",
  "Recreate this WDTT server with a NEW identity — every user re-imports":
    "Пересоздать сервер WDTT с НОВЫМИ ключами — переносить придётся всем",
  "Found on the node — not managed by the panel. Open to Adopt or Ignore.":
    "Найден на ноде, панель им не управляет. Откройте, чтобы подключить или скрыть.",
  "A WDTT server is running on it": "На нём работает сервер WDTT",
  "Ignored candidate — Settings-style dismissed; open to Un-ignore": "Скрытый кандидат — откройте, чтобы вернуть",
  "Found on the node — the panel doesn't manage it. Adopt to manage, or Ignore.":
    "Найден на ноде, панель им не управляет. Подключите или скройте.",
  "Failed to request update.": "Не удалось запросить обновление.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Failed to start update.": "Не удалось запустить обновление.",
  // Last-resort text in an update row when the server answered !ok with nothing to quote.
  // Stands alone in a narrow cell, so it stays a bare verb rather than a sentence.
  "failed": "не удалось",
  "Couldn't check for updates.": "Не удалось проверить обновления.",
  "No notes for this release.": "Описания у этого выпуска нет.",
  "See the changelog for what's new.": "Что нового — в списке изменений.",
  "What's new in {v}": "Что нового в {v}",
  "Panel services need attention": "Службам панели нужно внимание",
  "Port scans": "Сканы портов",
  "Torrents caught": "Поймано торрентов",
  "Scanners flagged": "Отмечено сканеров",
  "just created, not seen yet": "только создан, ещё не виден",
  "server stale — can't confirm": "сервер молчит — не подтвердить",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Username can't be empty.": "Имя пользователя не может быть пустым.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Username can't contain a colon.": "В имени пользователя не может быть двоеточия.",
  "Enter your current password to confirm.": "Введите текущий пароль для подтверждения.",
  "New passwords don't match.": "Новые пароли не совпадают.",
  "New password must be at least 8 characters.": "В новом пароле должно быть не меньше 8 знаков.",
  "Failed to update.": "Не удалось обновить.",
  "Updated. Reloading — sign in with your new credentials…": "Обновлено. Перезагружаем — войдите с новыми данными…",
  "Device added": "Устройство добавлено",
  "Device removed": "Устройство удалено",
  "Node came online": "Нода на связи",
  "Node went offline": "Нода пропала",
  "Failed to save webhook": "Не удалось сохранить вебхук",
  "Failed to create token": "Не удалось создать токен",
  "API on — tokens are accepted": "API включён — токены принимаются",
  "API off — all tokens are rejected": "API выключен — токены отклоняются",
  "Cloudflare can't reach this port": "Cloudflare не достучится до этого порта",
  "If this panel is behind Cloudflare, this port won't be reachable.":
    "Если панель стоит за Cloudflare, этот порт будет недоступен.",
  "Fix the highlighted port first.": "Сначала исправьте отмеченный порт.",
  "The panel and subscription are swapping ports — a single host can't swap two ports at once. First move one of them to a spare free port and Save, then set both to their final ports and Save again.":
    "Панель и подписка меняются портами, а разом поменять два порта на одной машине нельзя. Переведите сначала одну на любой свободный порт и сохраните, потом задайте обоим итоговые порты и сохраните ещё раз.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Save failed.": "Сохранить не удалось.",
  "•••••••• (set — leave blank to keep)": "•••••••• (задан — пусто = как есть)",
  "Zone:DNS:Edit token": "Токен Zone:DNS:Edit",
  "Zone:SSL and Certificates:Edit token": "Токен Zone:SSL and Certificates:Edit",
  "Port must be a number between 1 and 65535": "Порт должен быть числом от 1 до 65535",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Setup failed": "Настроить не удалось",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Reset failed": "Сбросить не удалось",
  "Set up encryption": "Настроить шифрование",
  "Show the key again — it never leaves your browser": "Показать ключ снова — он не покидает браузер",
  "Unlock the vault first to reveal its key": "Сначала откройте хранилище, чтобы увидеть ключ",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Unlock failed": "Открыть не удалось",
  "Migration failed": "Перенос не удался",
  "Encrypt remaining": "Зашифровать остальные",
  "Encrypt stored configs": "Зашифровать конфиги",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Couldn't start update": "Не удалось запустить обновление",
  "Enter your current password to confirm the change.": "Введите текущий пароль, чтобы подтвердить изменение.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Failed to save.": "Сохранить не удалось.",
  "Enabling interface-key escrow seals each server's interface key under your Encryption Vault key. Unlock it to apply.":
    "При включении ключ интерфейса каждого сервера запечатывается вашим ключом из хранилища. Откройте хранилище, чтобы применить.",
  "Enabling key escrow needs the Encryption Vault unlocked.": "Для включения нужно открыть хранилище ключей.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Couldn't update key escrow.": "Не удалось изменить хранение ключей.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Couldn't save block lists.": "Не удалось сохранить списки блокировок.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Couldn't update credentials.": "Не удалось изменить учётные данные.",
  "Saved. Reloading — sign in with your new credentials…": "Сохранено. Перезагружаем — войдите с новыми данными…",
  "the panel didn't respond. Nothing was lost; try again.": "панель не ответила. Ничего не потеряно, повторите.",
  "Heads up: changing a node's mesh subnet, interface prefix, or AWG params re-provisions its mesh links — it briefly drops off the mesh while every node linked to it pulls the new config and reconnects.":
    "Учтите: смена подсети сети, префикса интерфейсов или параметров AWG пересоберёт подключения ноды — она ненадолго выпадет из сети, пока каждый сосед забирает новые настройки и переподключается.",
  "Routing lists — presets / custom": "Списки маршрутизации — готовые и свои",
  "Content filters — categories / lists": "Фильтры содержимого — категории и списки",
  "Authentication — panel credentials": "Вход — учётные данные панели",
  "Turn proxies — forks / colours / VK link": "Turn-прокси — сборки, цвета, ссылка VK",
  "Display — theme / status timing": "Вид — тема и время статусов",
  "Days are counted in {v1}": "Сутки считаются по поясу {v1}",
  "Days are counted in this server's zone": "Сутки считаются по поясу этого сервера",
  "System mesh defaults": "Умолчания системной сети",
  "Geo lists will refresh on each node's next sync.": "Гео-списки обновятся при следующей синхронизации нод.",
  "Couldn't save the list.": "Не удалось сохранить список.",
  "Content filters": "Фильтры содержимого",
  "Routing lists": "Списки маршрутизации",
  "Filtering runs on the entry node — where a client's tunnel lands. Exit and relay hops in a multi-hop path never see the client, so there's nothing there for them to filter.":
    "Фильтрация работает на входной ноде — там, где заканчивается туннель клиента. Выходные и промежуточные ноды клиента не видят, фильтровать им нечего.",
  "Routing runs on the entry node — where a client's tunnel lands. Exit and relay hops in a multi-hop path just forward what's already been steered.":
    "Маршрутизация работает на входной ноде — там, где заканчивается туннель клиента. Выходные и промежуточные ноды лишь передают то, что уже направлено.",
  "Turn proxies are on": "Turn-прокси включены",
  "Turn proxies are off": "Turn-прокси выключены",
  "Self-contained WDTT server — owns its own WireGuard interface (not a WG/AWG front)":
    "Самостоятельный сервер WDTT — со своим интерфейсом WireGuard (не надстройка над WG/AWG)",
  "Works with WireGuard and AmneziaWG interfaces": "Работает с интерфейсами WireGuard и AmneziaWG",
  "Auto-updates are off — use “Check for updates” below to update manually.":
    "Автообновление выключено — обновляйте вручную кнопкой «Проверить обновления» ниже.",
  "The panel checks at this local time, on the chosen cadence.":
    "Панель проверяет в это местное время, с выбранной частотой.",
  "Content filters providers": "Поставщики фильтров",
  "Routing lists providers": "Поставщики списков",
  // Curated has no switch (§6.5): it stands in the slot where a fetched provider says «обновлён 3 ч назад».
  "always on": "всегда включены",
  "The panel maintains and resolves these itself — there is no provider to enable, and nothing to turn off":
    "Панель ведёт и собирает их сама — включать нечего и выключать нечего.",
  "Enabled — its lists are selectable": "Включён — его списки доступны",
  "Off — its lists are hidden and deactivated on nodes": "Выкл — его списки скрыты и отключены на нодах",
  "When this provider's data was last pulled to the panel":
    "Когда данные этого поставщика в последний раз тянулись в панель",
  "No list from this provider has been routed yet — nothing pulled":
    "Ни один его список ещё не использовался — тянуть было нечего",
  "On — you can create custom lists": "Вкл — можно создавать свои списки",
  "Off — the Custom lists section is hidden": "Выкл — раздел своих списков скрыт",
  "On — its lists are selectable in Blocking": "Вкл — его списки доступны в блокировках",
  "Continuous mode ignores the time — nodes refresh whenever a list is older than the TTL.":
    "Непрерывный режим время не смотрит — ноды обновляют список, как только он старше срока.",
  "Nodes update at this local time, on the chosen cadence.":
    "Ноды обновляются в это местное время, с выбранной частотой.",
  "Update all lists now": "Обновить все списки",
  "Live tunnels and creation-time QRs are unaffected, but you won't be able to re-view a device's QR/config later — you'd rotate its key and re-distribute.":
    "На живые туннели и QR при создании это не влияет, но посмотреть конфиг или QR устройства позже не выйдет — придётся сменить ключ и раздать заново.",
  "Client configs are stored encrypted at rest (the server can't read the private keys) so a device's QR stays re-viewable — you unlock it with your encryption key below. Requires the encryption key.":
    "Конфиги клиентов хранятся зашифрованными (сервер не читает приватные ключи), поэтому QR устройства можно посмотреть снова — открыв его своим ключом ниже. Нужен ключ шифрования.",
  "Set default": "По умолчанию",
  "Edit list": "Правка списка",
  "New list": "Новый список",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Couldn't start setup.": "Не удалось начать настройку.",
  "That code isn't valid — try the current one.": "Код не подходит — введите текущий.",
  "Couldn't disable — check your password and code.": "Не удалось выключить — проверьте пароль и код.",
  "Set up two-factor": "Настроить вход по коду",
  "Give the user a name.": "Дайте пользователю имя.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "couldn't create user": "не удалось создать пользователя",
  "No devices assigned to this user yet.": "У этого пользователя пока нет устройств.",
  // budget-ok: an empty-state block — nothing beside it
  "No unassigned devices to add.": "Свободных устройств для добавления нет.",
  "Unassign from this user": "Отвязать от пользователя",
  "Assign to this user (keeps its key)": "Назначить (ключ сохранится)",
  "Add devices · {v1}": "Добавить устройства · {v1}",
  "Add devices": "Добавить устройства",
  "finding a free address…": "ищем свободный адрес…",
  "Full tunnel by default. Narrow for split tunnel.": "По умолчанию весь трафик. Сузьте для раздельного туннеля.",
  "Comma-separated IPs. Blank = no DNS line.": "Адреса через запятую. Пусто — строки DNS не будет.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Pick at least one connection.": "Выберите хотя бы одно подключение.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "generating key…": "создаём ключ…",
  // an all-keyless peer mints no keypair — its credential is the panel-owned access password
  "creating device…": "создаём устройство…",
  "A connection has an invalid address.": "У одного из подключений неверный адрес.",
  "Apply these changes?": "Применить изменения?",
  "This device's private key isn't available here, so new connections get the same key + PSK but a fresh QR / config can't be generated.":
    "Приватного ключа устройства здесь нет, поэтому новые подключения получат тот же ключ и PSK, но свежий QR или конфиг не собрать.",
  "store_configs is off, so the client's private key isn't kept — new connections get the same key + PSK, but a fresh QR can't be shown.":
    "store_configs выключен, приватный ключ клиента не хранится — новые подключения получат тот же ключ и PSK, но показать свежий QR не выйдет.",
  "Each address must be a valid IPv4.": "Каждый адрес должен быть верным IPv4.",
  "Expiry can't be later than the subscription's (": "Срок не может быть позже подписки (",
  "Saved (some changes couldn't be persisted).": "Сохранено (часть изменений записать не удалось).",
  "Device updated.": "Устройство обновлено.",
  "Link rotated — the old one no longer works.": "Ссылка сменена — прежняя больше не работает.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Rotate failed.": "Сменить не удалось.",
  // a phone's Rotate on one device: what it says when there is nothing to rotate, or only some credentials went through (review F67, F68)
  "This device has nothing to rotate.": "У этого устройства нечего менять.",
  "the csqtt link": "ссылка csqtt",
  "the WDTT link": "ссылка WDTT",
  "the keypair": "ключи",
  "Not everything was rotated: {why}. Already replaced: {done} — send the user the new one.": "Сменено не всё: {why}. Уже заменено: {done} — отправьте пользователю новое.",
  "Keys rotated — send the user the new QR / config; the old one no longer works.":
    "Ключи сменены — отправьте пользователю новый QR или конфиг, прежний не работает.",
  "Pick a user to assign this device to — the existing key and config are kept, applied when you Save.":
    "Выберите, кому назначить устройство — ключ и конфиг сохранятся, применится при сохранении.",
  "Reassigning rotates the keys; you'll confirm on Save and the new user needs a fresh config.":
    "Передача другому меняет ключи; подтвердите при сохранении, новому владельцу нужен свежий конфиг.",
  "On Save you'll confirm unassigning — access is revoked and the keys rotate.":
    "При сохранении подтвердите отвязку — доступ пропадёт, ключи сменятся.",
  "On Save you'll confirm reassigning — the current user loses access for good and the new user needs a fresh config.":
    "При сохранении подтвердите передачу — прежний владелец теряет доступ навсегда, новому нужен свежий конфиг.",
  "Give the node a name.": "Дайте ноде имя.",
  "couldn't create node": "не удалось создать ноду",
  "A label for this node — you can rename it anytime. The swatches set its colour per theme.":
    "Название ноды — переименовать можно когда угодно. Образцы задают цвет для каждой темы.",
  "Node created": "Нода создана",
  "New token": "Новый токен",
  "A label for this node — rename anytime, nothing else changes. The swatches set its colour per theme.":
    "Название ноды — переименование ничего больше не меняет. Образцы задают цвет для каждой темы.",
  // budget-ok: a note under the removal steps — its own block
  "No devices reference it.": "На него не ссылается ни одно устройство.",
  "the panel didn't respond in time": "панель не ответила вовремя",
  "No connection to the panel. Check the network and try again.": "Нет связи с панелью. Проверьте сеть и попробуйте ещё раз.",
  "The node is setting it up": "Нода его настраивает",
  "Queued — the node creates these one at a time": "В очереди — нода создаёт их по одному",
  "Listen IP is required.": "Нужен адрес прослушивания.",
  "Forward-to must be host:port.": "Пересылать нужно в виде хост:порт.",
  "That interface is no longer on this node — pick another.": "Этого интерфейса больше нет на ноде — выберите другой.",
  "{v1} · CLI client (desktop)": "{v1} · CLI-клиент (компьютер)",
  "Failed to save the title.": "Не удалось сохранить название.",
  "Random 64-hex key copied — paste it into the parameters":
    "Случайный ключ из 64 знаков скопирован — вставьте его в параметры",
  "Auto-filled for each real proxy — read-only": "Подставляется для каждого прокси — только чтение",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "This proxy's command — read-only": "Команда запуска этого прокси — только чтение",
  "Manual import — copy the link, then paste or scan it in the app":
    "Перенос вручную — скопируйте ссылку и вставьте или отсканируйте её в приложении",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Save failed": "Сохранить не удалось",
  "Version change requested — applies on each node's next sync.":
    "Смена версии запрошена — применится при следующей синхронизации.",
  "Failed to cancel.": "Отменить не удалось.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Failed to restart.": "Перезапустить не удалось.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Failed to stop.": "Остановить не удалось.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Failed to start.": "Запустить не удалось.",
  "Enter the absolute path to the .service unit.": "Укажите полный путь к файлу .service.",
  "WDTT fields aren't ready yet.": "Поля WDTT ещё не готовы.",
  "Forwards-to must be host:port.": "Пересылать нужно в виде хост:порт.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Turn-proxy install failed.": "Установить turn-прокси не удалось.",
  "No forks enabled — turn them on in Panel settings → Turn proxies.":
    "Ни одна сборка не включена — включите их в «Настройках панели → Turn-прокси».",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Subnet must be an IPv4 CIDR (e.g. 10.66.66.1/24).": "Подсеть задаётся как IPv4 CIDR, например 10.66.66.1/24.",
  "The DTLS listen port and internal WG port must differ.": "Порт DTLS и внутренний порт WG должны различаться.",
  "creating WDTT server… (the node installs it on its next sync)":
    "создаём сервер WDTT… (сервер поставит его при следующей синхронизации)",
  "The DTLS port and the internal WG port must differ.": "Порт DTLS и внутренний порт WG должны различаться.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Restore failed.": "Восстановить не удалось.",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Recreating with a fresh identity — users must re-import.":
    "Пересоздаём с новыми ключами — пользователям придётся переносить заново.",
  "This server is being adopted — wait for the node to finish": "Сервер подключается — дождитесь окончания",
  // budget-ok: a message bar / notice — full width, wraps, nothing beside it
  "Action failed.": "Действие не выполнено.",
  "Display rendered": "Показать разобранным",
  "Display raw": "Как есть",
  "the interface didn't come up": "интерфейс не поднялся",
  "the interface didn't stop": "интерфейс не остановился",
  "didn't come back up": "не поднялся обратно",
  "Custom IP — e.g. 203.0.113.5": "Свой адрес — например, 203.0.113.5",
  "e.g. 203.0.113.5": "например, 203.0.113.5",
  "Device name": "Имя устройства",
  "e.g. tun0": "например, tun0",
  "Dark theme": "Тёмная тема",
  "Light theme": "Светлая тема",
  "Inbound links": "Входящие связи",
  "Mesh connections": "Связи сети",
  "Online users": "Кто в сети",
  "Updated user": "Изменён",
  "Created user": "Создан",
  "act|Updated device": "Устройство изменено",
  "Created peer": "Устройство создано",
  "Subscription server": "Сервер подписок",
  "Network & TLS helper": "Помощник сети и TLS",
  "One-click self-update": "Обновление одной кнопкой",
  "Panel server": "Сервер панели",
  "AmneziaWG datapath": "Путь данных AmneziaWG",
  "the subscription server isn’t installed — subscribers can’t load their configs":
    "сервер подписок не установлен — подписчики не получат свои конфиги",
  "the subscription server isn’t running — subscribers can’t load their configs":
    "сервер подписок не запущен — подписчики не получат свои конфиги",
  "the subscription server won’t start again after a reboot": "после перезагрузки сервер подписок сам не поднимется",
  "Panel URL and address changes can’t be applied until it’s restored":
    "«Адрес панели» и смену адреса не применить, пока он не восстановлен",
  "Panel URL and address changes can’t be applied right now":
    "«Адрес панели» и смену адреса сейчас применить нельзя",
  "the network helper won’t start again after a reboot": "после перезагрузки помощник сети сам не поднимется",
  "the one-click Update button won’t work (a manual update still will)":
    "кнопка «Обновить» работать не будет (обновление вручную — будет)",
  "the one-click Update button won’t work right now": "кнопка «Обновить» сейчас не сработает",
  "one-click self-update won’t arm again after a reboot":
    "после перезагрузки обновление одной кнопкой само не включится",
  "the panel won’t start again after a reboot": "после перезагрузки панель сама не поднимется",
  "the AmneziaWG kernel module isn’t built or loaded — awg interfaces can’t come up; running Update rebuilds it":
    "модуль ядра AmneziaWG не собран или не загружен — интерфейсы awg не поднимутся; «Обновить» пересоберёт его",
  // budget-ok: a note under the removal steps — its own block, wraps
  "{v1} reference it; {n} live only here and will be dropped.":
    "На него ссылаются {v1}; из них {n} живут только здесь и пропадут.",
  "{v1} reference it.": "На него ссылаются {v1}.",
  "Invalid targets: {list}": "Неверные назначения: {list}",
  "Invalid target: {list}": "Неверное назначение: {list}",
  "This reconfigures the interface on the node. Existing devices will NOT be able to connect using their old configs — you'll need to re-issue and re-distribute the QR codes. The interface's keys and devices are kept.":
    "Интерфейс на ноде будет перенастроен. Прежние конфиги устройств работать НЕ будут — QR придётся перевыпустить и раздать заново. Ключи интерфейса и сами устройства сохранятся.",
  "This list has no routable records": "В списке нет записей для маршрутов",
  "ON — the node remembers each learned IP": "ВКЛ — нода запоминает каждый выученный адрес",
  "Ignored — the panel isn't managing it. Open to Un-ignore or Adopt.":
    "Скрыт — панель им не управляет. Откройте, чтобы вернуть или подключить.",
  "Type not established — you choose it when adopting": "Тип не определён — выберете при подключении",
  "Mechanism blocking": "По механизмам",
  "Cloudflare's proxy only reaches origin HTTPS on {ports}.":
    "Прокси Cloudflare ходит на HTTPS источника только по портам {ports}.",
  "A cf15 origin certificate is only valid behind Cloudflare, so this port won't work — pick one of those.":
    "Сертификат cf15 действителен только за Cloudflare, поэтому этот порт не подойдёт — выберите один из указанных.",
  "If it IS behind Cloudflare, restrict this port to Cloudflare's IP ranges:":
    "Если панель всё-таки за Cloudflare, откройте этот порт только для адресов Cloudflare:",
  "Setting up…": "Настраиваем…",
  "Updating…": "Обновляем…",
  "Auto (public IP)": "Авто (внешний IP)",
  "Auto (public IP {v1})": "Авто (внешний IP {v1})",
  "Auto moves to this node's new public IP once the old one is gone from it. Configs and links already handed out keep the old address: re-issue them after a change.": "Авто переходит на новый внешний IP ноды, как только старого на ней больше нет. Уже выданные конфиги и ссылки сохраняют старый адрес: после смены выдайте их заново.",
  "This node reports no public address, so Auto has nothing to follow.": "Нода не сообщает ни одного внешнего адреса, так что Авто следовать не за чем.",
  "WDTT server": "Сервер WDTT",
  "not a valid IPv4 address": "неверный адрес IPv4",
  "You've unchecked every interface, so there's nothing left to connect this device to — saving will completely delete it. Its access is revoked everywhere and its config / QR stops working. This action is irreversible. Are you sure you want to continue?":
    "Вы сняли отметки со всех интерфейсов, подключать устройство больше некуда — при сохранении оно будет удалено совсем. Доступ пропадёт везде, конфиг и QR перестанут работать. Отменить это нельзя. Продолжаем?",
  "Device connections": "Подключения устройства",
  "Opens the app automatically": "Открывает приложение само",
  "Adopt turn-proxy": "Принять turn-прокси",
  "This rewrites every device's link — the endpoint and DTLS port are part of it. Existing users must re-import from their subscription page. The server key and devices are kept; the server briefly reconnects.":
    "Ссылки всех устройств изменятся — адрес и порт DTLS входят в них. Придётся перенести конфиг заново со страницы подписки. Ключ сервера и устройства сохранятся, сервер ненадолго переподключится.",
  "This rewrites every device's link — the internal WG port is part of it. Existing users must re-import from their subscription page. The server key and devices are kept; the server briefly reconnects.":
    "Ссылки всех устройств изменятся — внутренний порт WG входит в них. Придётся перенести конфиг заново со страницы подписки. Ключ сервера и устройства сохранятся, сервер ненадолго переподключится.",
  "Detected *{v1}*{v2} — change only if wrong": "Это *{v1}*{v2} — меняйте, если неверно",
  "Pick the fork this server runs": "Укажите, какая сборка здесь работает",
  "Scrape config": "конфиг сбора",
  "generating…": "создаём…",
  "deleting…": "удаляем…",
  "interface {v1} is down — {v2}": "интерфейс {v1} не работает — {v2}",
  "missing on every server": "нет ни на одном сервере",
  "missing on some live servers": "нет на части живых серверов",
  "created — not seen on a node yet": "создан — на ноде ещё не виден",
  "reaching the server but the handshake never completes — likely DPI / MTU / wrong {v1} params":
    "до сервера доходит, но рукопожатие не завершается — похоже на DPI, MTU или неверные параметры {v1}",
  "this device's access date has passed": "срок доступа этого устройства истёк",
  "the subscription's access date has passed": "срок доступа по подписке истёк",
  "Where the panel itself is reached.": "По этому адресу открывается сама панель.",
  " Your proxy fronts this URL and forwards to the internal address below — the two are independent.":
    " Этот адрес отдаёт ваш прокси, а дальше идёт на внутренний адрес ниже — они независимы.",
  "Where the swg-sub page is reached (a separate service; changing it only restarts swg-sub).":
    "По этому адресу открывается страница подписок (это отдельная служба; смена перезапустит только swg-sub).",
  "Two-factor authentication": "Двухфакторный вход",
  "missing on some servers": "нет на части серверов",
  "handshake never completes": "рукопожатие не проходит",
  "no inbound data flowing": "входящих данных нет",
  "vault blob failed its integrity check": "хранилище не прошло проверку целостности",
  "no encryption key for this user": "у пользователя нет ключа шифрования",
  "no subscription for this user": "у этого пользователя нет подписки",
  "the action failed on the node": "действие не выполнилось на ноде",
  "no rules yet": "правил пока нет",
  "endpoint and listen port": "адрес и порт",
  "the selected user": "выбранному",
  "no routable records": "нет записей маршрутов",
  "this node": "эта нода",
  "no snapshot yet": "снапшота пока нет",
  "no health data reported": "данных о состоянии нет",
  "fleet nodes not shown": "ноды флота не показаны",
  "by list size": "по размеру",
  "on a stale server": "на молчащем сервере",
  // the attention row's word after a count («1 устройство без сервера», «5 устройств со сбоем»): a phrase that reads with any
  // number, as «на молчащем сервере» (the operator 2026-12-01, «Short phrases»)
  "attn|dangling": "без сервера",
  "attn|restricted": "под фильтром",
  "attn|faulty": "со сбоем",
  "attn|pending": "в ожидании",
  "the new address": "новый адрес",
  "the change": "изменение",
  "this mode": "этот режим",
  "this device": "это устройство",
  "no free address": "нет свободных",
  "service is not running on the node": "служба на ноде не запущена",
  "Service keeps crashing on the node": "Служба на ноде постоянно падает",
  "Clients can reach it, but every session through it is cut each time it dies. Its journal on the node says why.":
    "Клиенты до него достучатся, но каждое падение обрывает все сессии через него. Почему он падает — видно в его журнале на ноде.",
  "no devices online": "устройств в сети нет",
  "no one online": "никого в сети",
  // budget-ok: the app-bar tabs — measured in the real header, not estimated (see below)
  "nav|Overview": "Обзор",
  "nav|Live": "Онлайн",
  "nav|Users": "Пользователи",
  "nav|Nodes": "Ноды",
  "nav|Devices": "Устройства",
  "How this panel is deployed": "Как развёрнута эта панель",
  "Lock encryption key": "Запереть ключ шифрования",
  "Language": "Язык",
  "Theme": "Тема",
  "Panel settings": "Настройки панели",
  // lowercase state/label tags — the vocabulary mirrors status|… and ifop|… above
  "tag|missing": "пропал",
  "tag|ghost": "призрак",
  "tag|stopped": "остановлен",
  "tag|down": "лежит",
  "tag|gone": "исчез",
  "tag|starting": "запуск",
  "tag|restarting": "перезапуск",
  "tag|restoring": "возврат",
  "tag|converting": "конвертация",
  "tag|modified": "изменён",
  "tag|ready": "готов",
  "tag|running": "работает",
  "tag|paused": "пауза",
  "tag|present": "есть",
  "tag|adopting": "подключение",
  "tag|uninstalled": "удалён",
  "tag|offline": "не на связи",
  "tag|re-provisioning": "пересборка",
  "tag|flagged for removal": "помечен к удалению",
  "tag|restarted": "перезапущен",
  // MEASURED in the real turn card (286px wide, its drag grip and TURN badge beside it): «падает по кругу» ran 125px
  // against the English 113px and cut even a fork's default title (WINGS-N → WING…); «падает» is 70px and leaves it
  // whole. The loop itself is spelled out where there is room — the tag's popup and the node's issue line.
  "tag|crash-looping": "падает",
  "tag|pending": "ожидает",
  "tag|unsaved": "не сохр.",
  "tag|orphan": "сирота",
  "tag|hidden": "скрыт",
  "No longer offered for new proxies — listed while a node still runs it": "Больше не предлагается для новых прокси — показан, пока он работает на какой-нибудь ноде",
  "hdr|Encrypted DNS": "Шифрованный DNS",
  "The Encryption Vault is locked, so this device's stored config can't be read. Unlock it to show the QR — the config has not been lost.":
    "Хранилище ключей заблокировано, поэтому сохранённый конфиг этого устройства не прочитать. Разблокируйте его, чтобы показать QR — конфиг не потерян.",
  "This config was encrypted with a previous encryption key and can no longer be opened. Re-issue this device to give it a fresh config and QR.":
    "Этот конфиг зашифрован предыдущим ключом шифрования и больше не открывается. Перевыпустите устройство, чтобы получить новый конфиг и QR.",
  "its encryption bucket was sealed with a previous encryption key": "его хранилище запечатано предыдущим ключом шифрования",
  "This client resolves names over encrypted DNS, which the node can't see, so its hostname rules don't match and those sites leave by this node — rules by IP still route. Switch the client to plain DNS, move this node to an SNI mode, or turn on the interface's DoH / DoT / DoQ block.":
    "Этот клиент разрешает имена через шифрованный DNS, которого нода не видит, поэтому его правила по имени хоста не срабатывают и эти сайты уходят через эту ноду — правила по IP при этом работают. Переключите клиента на обычный DNS, переведите ноду в режим SNI или включите на интерфейсе блокировку DoH / DoT / DoQ.",
  "tag|unassigned": "свободен",
  "val|total": "всего",
  "val|online": "в сети",
  "tag|direct": "напрямую",
  "tag|cascade": "каскад",
  "tag|smart": "умный",
  "tag|custom": "свой",
  "tag|heavy": "тяжёлый",
  "tag|restricted": "фильтр",
  "tag|untitled": "без имени",
  // Panel-service issue: the session-signing key could not be persisted.
  "Session key": "Ключ сессий",
  "can’t be saved": "не сохраняется",
  "the panel can't save the key it signs sign-ins with ({v1}), so everyone is signed out whenever it restarts — its state directory is owned by another user":
    "панель не может сохранить ключ, которым подписывает входы ({v1}), поэтому при каждом её перезапуске всех выкидывает из панели — каталогом её состояния владеет другой пользователь",
  "val|auto": "авто",
  // Peers toolbar: collapse each peer's deployments into one row. Own keys — the bare words are
  // used elsewhere as nouns; these are the switch's two states.
  "btn|Group": "Объединить",
  "btn|Grouped": "Объединено",
  // the grouped row's IF badge: the row stands for several deployments, so it counts them
  "{n} interfaces": "{n} интерф.",
  "This device's interfaces": "Интерфейсы этого устройства",
  "Other interfaces of this device": "Другие интерфейсы этого устройства",
  "Collapse each device's connections into one row": "Свернуть подключения каждого устройства в одну строку",
  "One row per device — its other connections are behind the +N": "По строке на устройство — остальные его подключения за +N",
  // the address column on a self-contained turn row: its server mints the client IP on connect
  "val|auto IP": "авто IP",
  "tag|unbound": "не привязан",
  // ── strings that sat bare BESIDE a translated one (see .campaign/i18n-bare.mjs) ──
  // Every entry here was English in a Russian panel: a ternary's other branch, a label table's odd row,
  // a status line, a fallback after `||`. The old audit could not see them — it proves each T() HAS a
  // translation, never that a visible string IS a T().

  // the node rail: the name is a SLOT, because "Hide msk-1" and "Скрыть msk-1" are not the same shape
  "Hide {v1}": "Скрыть {v1}",
  "Show {v1}": "Показать {v1}",
  "Go to {v1}": "Перейти к {v1}",
  // budget-ok: title, no layout
  "Down — {v1}": "Не в сети — {v1}",
  "not reporting": "не отвечает",

  // interface create/edit
  "Letters, digits, _ and -, up to 15 characters.": "Буквы, цифры, _ и -, до 15 символов.",
  "Name: 1–40 chars, letters/digits/-/_ only.": "Имя: 1–40 символов, только буквы/цифры/-/_.",
  "1–40 chars: letters, digits, - or _ only.": "1–40 символов: только буквы, цифры, - или _.",
  "Blank = 1280.": "Пусто = 1280.",
  "val|down": "не работает",          // a datapath, after "wireguard-go · "
  "val|disabled": "отключён",         // a webhook, after its event list

  // the working states — lowercase, they follow nothing and start no sentence
  "requesting…": "запрашиваю…",
  "creating…": "создаю…",
  "applying…": "применяю…",
  "Encrypting…": "Шифрую…",
  "Starting…": "Запускаю…",

  // failures that fall back when the server said nothing
  "Failed.": "Не удалось.",
  "Couldn't retry": "Повтор не удался",
  "couldn't generate": "не удалось создать",
  "Saved.": "Сохранено.",
  // budget-ok: settings status line, a block that wraps

  // a peer with no name, and a peer with no user
  "(device)": "(устройство)",
  "(unnamed)": "(без имени)",
  "val|Unassigned": "Без владельца",   // NOT status|Unassigned («Свободен»), which is width-capped for the peer grid

  // routing categories: the four Russia sets are sentences, so they translate; the brand rows do not
  "Russia — Government": "Россия — госсайты",
  "Russia — Banks": "Россия — банки",
  "Russia — Blocked (all)": "Россия — блокировки (всё)",
  "Russia — Blocked (media)": "Россия — блокировки (медиа)",
  "Facebook, Instagram & WhatsApp": "Facebook, Instagram и WhatsApp",
  "Disney+ streaming": "Стриминг Disney+",
  "VKontakte": "ВКонтакте",
  "Grok (xAI) — grok.com & x.ai": "Grok (xAI) — grok.com и x.ai",
  "val|Auto": "Авто",                  // the egress-IP picker's "no explicit IP" option

  // the protection tiles and their popover header
  "Blocked": "Блокировки",
  "Filtering": "Фильтрация",

  // the settings footer's list of what a Save will apply
  "Interfaces — colours / defaults": "Интерфейсы — цвета / умолчания",
  "Subscriptions — enable / languages": "Подписки — включение / языки",

  // turn-proxy: the verb is a NOUN in the slot — «Запрошено: переустановка turn-прокси»
  "val|update": "обновление",
  "val|reinstall": "переустановка",

  // the encrypt-configs report. ⚠️ These two were chosen by a ternary INSIDE the Trich call, so no tool
  // ever saw them as keys — they were missing from this catalog entirely and rendered English forever.
  // budget-ok: prose in a hint block, wraps
  "*{v1}* couldn't be encrypted (unassigned, or no stored key) — *rekey* or assign it to include: {v2}.":
    "*{v1}* не удалось зашифровать (без владельца или без сохранённого ключа) — *смените ключи* или назначьте владельца, чтобы включить: {v2}.",
  // budget-ok: prose in a hint block, wraps
  "*{v1}* couldn't be encrypted (unassigned, or no stored key) — *rekey* or assign them to include: {v2}.":
    "*{v1}* не удалось зашифровать (без владельца или без сохранённого ключа) — *смените ключи* или назначьте владельцев, чтобы включить: {v2}.",

  // ── csqtt (amurcanov's Rust rewrite of WDTT — self-contained raw-TUN VK-turn server) ──
  "csqtt needs a /24 tunnel subnet, e.g. 10.66.67.0/24.": "csqtt нужна подсеть туннеля /24, например 10.66.67.0/24.",
  "Max passwords must be a number.": "Максимум паролей должен быть числом.",
  "UDP DTLS listen (outside)": "Приём UDP DTLS (снаружи)",
  "Max devices": "Максимум устройств",
  "The panel and subscription are trading ports. Do it in two saves so one frees the port before the other takes it: first move the panel and Save, then set the subscription server's port and Save again.":
    "Панель и сервер подписок меняются портами. Сделайте это в два сохранения, чтобы один освободил порт до того, как его займёт другой: сначала перенесите панель и сохраните, затем задайте порт сервера подписок и сохраните ещё раз.",
  "The panel and subscription are trading ports. Do it in two saves so one frees the port before the other takes it: first move the subscription server and Save, then set the panel's port and Save again.":
    "Панель и сервер подписок меняются портами. Сделайте это в два сохранения, чтобы один освободил порт до того, как его займёт другой: сначала перенесите сервер подписок и сохраните, затем задайте порт панели и сохраните ещё раз.",
  "Cap on simultaneous access passwords · blank = 500": "Предел одновременных паролей доступа · пусто = 500",
  "a csqtt proxy": "прокси csqtt",
  " (CSQTT)": " (CSQTT)",
  " (CSQTT, starting)": " (CSQTT, запускается)",
  "csqtt link unavailable — the server isn't reporting yet.": "Ссылка csqtt недоступна — сервер ещё не отчитался.",
  "csqtt · keyless (server-minted address)": "csqtt · без ключей (адрес выдаёт сервер)",
  "csqtt link copied": "Ссылка csqtt скопирована",
  "Open the csqtt server — details and settings": "Открыть сервер csqtt — детали и настройки",
  "The node brings it up on its next sync": "Нода поднимет его на следующей синхронизации",
  "waiting for the node to bring it up…": "ждём, пока нода поднимет его…",
  "Edit csqtt server · {v1}": "Изменить сервер csqtt · {v1}",
  "{v1} CSQTT": "{v1} CSQTT",
  "Self-contained csqtt server — owns its own raw-TUN interface (not a WG/AWG front)":
    "Самодостаточный сервер csqtt — владеет своим raw-TUN интерфейсом (не надстройка над WG/AWG)",
  "The server assigns the address on connect": "Адрес назначает сервер при подключении",
  "A fresh access password is generated. The current csqtt link stops working — send the user their new link (from the subscription page) to re-import.":
    "Будет выпущен новый пароль доступа. Текущая ссылка csqtt перестанет работать — отправьте пользователю новую (со страницы подписки), чтобы он переимпортировал.",
  "csqtt assigns the address on connect": "Адрес назначает csqtt при подключении",
  "csqtt fields aren't ready yet.": "Поля csqtt ещё не готовы.",
  "Subnet must be an IPv4 /24 CIDR (e.g. 10.66.67.1/24).": "Подсеть должна быть IPv4 /24 CIDR (например 10.66.67.1/24).",
  "creating csqtt server… (the node installs it on its next sync)":
    "создаём сервер csqtt… (нода установит его на следующей синхронизации)",
  "csqtt server requested — the node installs it on its next sync. Add its devices on the Devices tab.":
    "Сервер csqtt заказан — нода установит его на следующей синхронизации. Устройства для него добавляйте на вкладке «Устройства».",
  "Built-in raw-IP tunnel": "Встроенный raw-IP туннель",
  "csqtt owns its own raw-IP TUN interface — devices attach to it directly (no forwards-to). It mints each device's address on connect; add + manage its devices on the Devices tab.":
    "csqtt владеет своим raw-IP TUN интерфейсом — устройства подключаются прямо к нему (никуда не перенаправляет). Адрес каждому устройству он выдаёт при подключении; добавляйте и ведите устройства на вкладке «Устройства».",
  "Auto-assigned to avoid collisions with this node's other servers, interfaces, and ports. /24 only.":
    "Назначается автоматически, чтобы не столкнуться с другими серверами, интерфейсами и портами этой ноды. Только /24.",
  "Connected to this csqtt server": "Подключены к этому серверу csqtt",
  // the online list's live streams (card 7): the streams no device row holds, and hackdiaz's own hold on a dead one
  "other clients": "другие клиенты",
  "hackdiaz holds a dropped stream for up to 30 min": "У hackdiaz оборванный поток держится до 30 мин",
  "CSQTT fork": "Форк CSQTT",
  "Bring this csqtt server up on the node": "Поднять этот сервер csqtt на ноде",
  "Take this csqtt server down (stays down until started)": "Остановить этот сервер csqtt (не поднимется, пока не запустите)",
  "Bounce this csqtt server on the node": "Перезапустить этот сервер csqtt на ноде",
  "csqtt server removed — the node tears it down on its next sync.":
    "Сервер csqtt удалён — нода снесёт его на следующей синхронизации.",
  "Delete csqtt server · {v1}": "Удалить сервер csqtt · {v1}",
  "Delete server": "Удалить сервер",
  "This removes the *{iface}* csqtt server and *unassigns + deletes* every device on it — its credential is a password on this server, so it means nothing once the server is gone. Type *{iface}* to confirm.":
    "Это удалит сервер csqtt *{iface}* и *отвяжет и удалит* все его устройства — их учётные данные это пароль на этом сервере, а без сервера он ничего не значит. Введите *{iface}* для подтверждения.",
  "The server's name, address and port.": "Название, адрес и порт сервера.",
  "Devices get their addresses inside the VPN from {addr}.": "Адреса внутри VPN устройства получают из {addr}.",
  "CSQTT fork: {v1}": "Форк CSQTT: {v1}",

  // ── what a peer publishes to its subscription (the clickable protocol tags) ──
  "Published to the subscription — click to hide it": "Публикуется в подписке — нажмите, чтобы скрыть",
  "Hidden from the subscription — click to publish it again": "Скрыто из подписки — нажмите, чтобы снова опубликовать",
  "This is the last kind of config this device publishes — a subscription can't be empty.":
    "Это последний вид конфига, который публикует это устройство, — подписка не может быть пустой.",
  "A device has to publish at least one kind of config — keep one selected.":
    "Устройство должно публиковать хотя бы один вид конфига — оставьте один выбранным.",

  "RAW-IP port — no WireGuard, no forward secrecy": "RAW-IP порт — без WireGuard, без прямой секретности",
  "This server is using port {v1} itself — move its listen or internal WG port before turning RAW on.":
    "Этот сервер сам занимает порт {v1} — сначала перенесите его порт приёма или внутренний порт WG, потом включайте RAW.",
  "RAW-IP moved from {v1} to {v2} — one raw listener per address.":
    "RAW-IP перенесён с {v1} на {v2} — на один адрес приходится один raw-слушатель.",
  "Move RAW-IP to this server?": "Перенести RAW-IP на этот сервер?",
  "Move RAW here": "Перенести RAW сюда",
  "*{holder}* offers RAW-IP on this address today. The app dials one fixed port for every server, so an address can only run one raw listener — turning it on here turns it off on *{holder}*. Its devices keep their links and fall back to WireGuard mode. Servers on this node's other IPs are untouched.":
    "Сейчас RAW-IP на этом адресе отдаёт *{holder}*. Приложение стучится на один и тот же порт для всех серверов, поэтому на адресе может работать только один raw-слушатель — включив его здесь, вы выключите его на *{holder}*. Его устройства сохранят ссылки и вернутся в режим WireGuard. Серверы на других IP этой ноды не затрагиваются.",
  "port {v1}": "порт {v1}",
  "The user switches connection mode to *raw* in the app — nothing else. The port isn't theirs to set: the app dials *{v1}* for every server and no link or subscription can carry another one, which is why the panel fixes it. Their link keeps working for WireGuard mode.":
    "Пользователю остаётся переключить режим соединения на *raw* — и всё. Порт задавать не ему: приложение стучится на *{v1}* для всех серверов, и никакая ссылка или подписка другой порт не передаёт — поэтому панель фиксирует его. Ссылка продолжит работать в режиме WireGuard.",
  "*{v1}* offers RAW on this address today. One address can only run one raw listener, so saving moves it here and turns it off there.":
    "Сейчас RAW на этом адресе отдаёт *{v1}*. На адресе может работать только один raw-слушатель, поэтому сохранение перенесёт его сюда и выключит там.",
  "Internal WireGuard port": "Внутренний порт WireGuard",
  "The internal WG port must be a number.": "Внутренний порт WG должен быть числом.",
  "Where the DTLS half forwards, on loopback. No client dials it and no link carries it, so changing it only restarts the server — but it must not sit on the RAW port.":
    "Куда DTLS-половина переправляет трафик, по локальной петле. Ни один клиент туда не стучится и ни одна ссылка его не передаёт, поэтому смена порта лишь перезапускает сервер — но занимать порт RAW он не должен.",
  "Adopt csqtt server · {v1}": "Принять сервер csqtt · {v1}",
  "Adopt this csqtt server — its devices are kept and imported": "Принять этот сервер csqtt — его устройства сохранятся и будут импортированы",
  "Adopting — the node takes it over on the next sync and its devices keep connecting.":
    "Принимаем — нода заберёт его на следующей синхронизации, и его устройства продолжат подключаться.",
  "Its *devices are kept* — the panel takes the server over on its own address and port, keeps serving every password it already had, and imports each one as a device you can see and manage.":
    "Его *устройства сохранятся* — панель заберёт сервер на его же адресе и порту, продолжит обслуживать все выданные им пароли и импортирует каждый пароль как устройство, которое вы видите и которым управляете.",
  "The running server is stopped and ours starts in its place, on the same port — clients reconnect within seconds.":
    "Работающий сервер будет остановлен, а наш поднимется на его месте, на том же порту — клиенты переподключатся за секунды.",
  "The node *can't read this server's password store* at {v1}, so its devices cannot come across. Adopting stops it and starts ours in its place with *no devices at all* — everyone it is serving right now is dropped, and you have nothing to re-issue their access from.":
    "Нода *не может прочитать хранилище паролей этого сервера* в {v1}, поэтому его устройства не перейдут. При приёме он будет остановлен, а наш поднимется на его месте *вообще без устройств* — все, кого он сейчас обслуживает, отвалятся, и восстановить их доступ будет не из чего.",
  "This usually means the server runs inside a container of its own, where the node can't reach its files. To keep its devices, stop it and re-create the server from the panel instead.":
    "Обычно это значит, что сервер работает в собственном контейнере, куда нода не достаёт до его файлов. Чтобы сохранить его устройства, остановите его и создайте сервер заново из панели.",
  "Adopt without its devices": "Принять без устройств",
  "I understand its current devices will be lost": "Я понимаю, что его текущие устройства будут потеряны",
  "couldn't be read": "не удалось прочитать",
  "the node can't read this server's password store at {v1}, so adopting would stop it and take over with NO devices — its clients would all be dropped. Confirm to adopt anyway.":
    "нода не может прочитать хранилище паролей этого сервера в {v1}: при приёме он будет остановлен, а мы заберём его БЕЗ устройств — все его клиенты отвалятся. Подтвердите, чтобы принять всё равно.",
  "A csqtt server is adopted from its card on the node page — the node finds it and offers it there.":
    "Сервер csqtt принимается со своей карточки на странице ноды — нода находит его и предлагает там.",
  "RAW needs port {v1} and {v2} is using it on this node — move that first":
    "RAW нужен порт {v1}, а его занимает {v2} на этой ноде — сначала перенесите его",
  "this server would need port {v1} for RAW, but it is already using it — move its listen or internal WG port first":
    "Этому серверу нужен порт {v1} для RAW, но он сам его занимает — сначала перенесите его порт приёма или внутренний порт WG",
  "{v1} has no RAW-IP mode — only some WDTT forks implement it": "У {v1} нет режима RAW-IP — его реализуют не все форки WDTT",
  "no csqtt instance '{v1}' on node {v2}": "на ноде {v2} нет экземпляра csqtt «{v1}»",
  "this node already manages a csqtt instance on {v1}": "эта нода уже управляет экземпляром csqtt на {v1}",
  "this node doesn't report a csqtt server on {v1} — refresh and try again":
    "эта нода не сообщает о сервере csqtt на {v1} — обновите и попробуйте снова",
  "the node couldn't tell which csqtt version runs on {v1}, and taking it over on a guess could cut off its clients — refresh and try again; if it stays unknown, stop that server and create one from the panel":
    "нода не смогла определить, какая версия csqtt работает на {v1}, а захват наугад может отключить его клиентов — обновите и попробуйте снова; если версия так и не определится, остановите этот сервер и создайте новый из панели",
  "This server runs csqtt {v1}, which this panel doesn't run: taking it over would cut off its clients.":
    "Этот сервер работает на csqtt {v1} — эту версию панель не запускает, и при захвате его клиенты потеряли бы связь.",
  "The node couldn't tell which csqtt version this server runs, and taking it over on a guess could cut off its clients. Refresh in a minute; if it stays unknown, stop that server and create one from the panel.":
    "Нода не смогла определить, какая версия csqtt работает на этом сервере, а захват наугад может отключить его клиентов. Обновите страницу через минуту; если версия так и не определится, остановите этот сервер и создайте новый из панели.",
  "this server runs csqtt {v1}, a version this panel doesn't run — taking it over would cut off its clients":
    "этот сервер работает на csqtt {v1} — эту версию панель не запускает, и при захвате его клиенты потеряли бы связь",
  "a csqtt server this panel doesn't manage already holds {v1} on this node — adopt it from the node's page to take it over with its devices, or pick another name":
    "сервер csqtt, которым эта панель не управляет, уже занимает {v1} на этой ноде — примите его со страницы ноды, чтобы забрать вместе с устройствами, или выберите другое имя",
  "this server's tunnel subnet isn't an IPv4 /24: {v1}": "подсеть туннеля этого сервера не IPv4 /24: {v1}",
  "unknown csqtt fork: {v1}": "неизвестный форк csqtt: {v1}",
  "this node has no endpoint address yet, so clients would have nothing to dial — set the node's endpoint host, or pass one with the adopt":
    "у этой ноды ещё нет адреса подключения, клиентам будет некуда стучаться — задайте адрес ноды или передайте его при приёме",
  "· {v1} connected": "· подключено {v1}",
  "Adopting brings its *{count}* across — open the install from its card to see them.":
    "Приём перенесёт его *{count}* — откройте установку с её карточки, чтобы их увидеть.",
  "Adopting brings its *{count}* across — each becomes an unassigned device you can hand to a user.":
    "Приём перенесёт его *{count}*: каждое станет свободным, и его можно выдать пользователю.",
  "Turn-proxy": "Turn-прокси",
  "RAW mode on": "RAW включён",
  "Extra flags": "Дополнительные флаги",
  // Force-DNS resolver's upstream (docs/DNS-SETTINGS-PLAN.md §4)
  "Upstream DNS": "Вышестоящий DNS",
  "upstream DNS → {v1}": "вышестоящий DNS → {v1}",
  "Where this node's resolver sends the lookups it answers for Force-DNS clients. Empty = 1.1.1.1, 8.8.8.8. Up to four addresses, each optionally with #port (a local resolver like 127.0.0.1#5335 works). If none of them answers, clients on this node can't resolve names.": "Куда резолвер этой ноды отправляет запросы, на которые он отвечает клиентам Force-DNS. Пусто = 1.1.1.1, 8.8.8.8. До четырёх адресов, у каждого можно указать #порт (подойдёт и локальный резолвер, например 127.0.0.1#5335). Если ни один не отвечает, клиенты этой ноды не смогут разрешать имена.",
  "In effect on this node: {v1}": "Сейчас на ноде: {v1}",
  "Not on the node yet — it still asks {v1}. It applies on the next sync.": "На ноде ещё не применено — она пока спрашивает {v1}. Применится при следующей синхронизации.",
  "This node is too old to use this setting — it keeps asking {v1} until it is updated.": "Эта нода слишком стара для этой настройки — она спрашивает {v1}, пока её не обновят.",
  "Upstream DNS takes at most four addresses.": "Вышестоящий DNS — не больше четырёх адресов.",
  "Upstream DNS: {v1} is not an IP address (optionally with #port).": "Вышестоящий DNS: {v1} — не IP-адрес (можно с #портом).",
  "Upstream DNS: {v1} can't answer DNS queries.": "Вышестоящий DNS: {v1} не может отвечать на DNS-запросы.",
  "Upstream DNS: {v1} is the node's own Force-DNS resolver — it would ask itself.": "Вышестоящий DNS: {v1} — это сам резолвер Force-DNS этой ноды, он спрашивал бы сам себя.",
  // client DNS of a WDTT / csqtt server (docs/DNS-SETTINGS-PLAN.md §3)
  "Client DNS": "DNS для клиентов",
  "Client DNS takes at most two addresses.": "DNS для клиентов — не больше двух адресов.",
  "Client DNS must be IPv4 addresses — {v1} is not one a phone can use.": "DNS для клиентов — только IPv4-адреса: {v1} телефон использовать не сможет.",
  "This fork's build can't set client DNS yet — its clients get {v1}.": "Сборка этого форка пока не умеет задавать DNS — клиенты получают {v1}.",
  "Saved now, applied once this node updates.": "Сохранится сейчас, применится после обновления ноды.",
  "Saved — not on the server yet. The node applies it on its next sync.": "Сохранено, но на сервере пока нет — нода применит при следующей синхронизации.",
  "This node runs Force-DNS: if this server's routing matches by domain, the node's own resolver answers its clients' plain DNS instead.": "На этой ноде Force-DNS: если маршрутизация этого сервера сопоставляет по доменам, обычные DNS-запросы его клиентов вместо этого обслуживает резолвер самой ноды.",
  "Extra flags set their own DNS, and that one wins over this field.": "В дополнительных флагах задан свой DNS — он важнее этого поля.",
  "Given to every client when it connects. Empty = not set by the panel; this fork's default is {v1}. Saving restarts the server.": "Передаётся каждому клиенту при подключении. Пусто = панель не задаёт; по умолчанию у этого форка {v1}. Сохранение перезапускает сервер.",
  "Given to every client when it connects. Empty = not set by the panel; this server gives {v1}. Saving restarts the server.": "Передаётся каждому клиенту при подключении. Пусто = панель не задаёт; сейчас этот сервер выдаёт {v1}. Сохранение перезапускает сервер.",
  "Given to every client when it connects. Saving restarts the server.": "Передаётся каждому клиенту при подключении. Сохранение перезапускает сервер.",
  "val|none": "нет",
  "tag|advanced": "подробно",
  // ── RAW-IP mode (qWDTT): a second listener that trades WireGuard for throughput ──────────────
  "RAW-IP mode": "Режим RAW-IP",
  "Accept RAW connections": "Принимать RAW-подключения",
  "RAW drops WireGuard's handshake: *no forward secrecy and no replay protection*. Anyone who later learns a device's password can read traffic they recorded earlier. Turn it on for people who need the speed and accept that.":
    "RAW убирает рукопожатие WireGuard: *нет forward secrecy и защиты от повтора*. Тот, кто потом узнает пароль устройства, прочитает записанный ранее трафик. Включайте для тех, кому нужна скорость и кого это устраивает.",
  "The node refused to install WDTT server {iface}: {err}": "Нода отказалась устанавливать WDTT-сервер {iface}: {err}",
  "This server was never installed — remove it or fix the cause": "Этот сервер так и не был установлен — удалите его или устраните причину",
  "Remove this WDTT server from the panel": "Удалить этот WDTT-сервер из панели",
  "no build published yet": "сборка ещё не опубликована",
  "The node refused to install this server, so it was never created: *{err}*. Fix that and create it again, or remove it — there is no identity to restore and nothing to recreate.": "Нода отказалась устанавливать этот сервер, поэтому он так и не был создан: *{err}*. Устраните причину и создайте заново — либо удалите: восстанавливать нечего, пересоздавать тоже.",
  "Remove this server": "Удалить сервер",
  "*No identity is escrowed for it*, so it can only come back with a new key — every user re-imports.": "*Личность сервера не депонирована*, поэтому он вернётся только с новым ключом — всем пользователям придётся переимпортировать.",
  "No published build for {v1} yet, so a node has nothing to install. Pick another fork.": "Для {v1} ещё нет опубликованной сборки — ноде нечего устанавливать. Выберите другой форк.",
  "Which csqtt server implements this instance": "Какой csqtt-сервер реализует этот инстанс",
  "CSQTT proxy": "CSQTT-прокси",
  "Enable RAW on new servers": "Включать RAW на новых серверах",
  "New servers start with RAW on": "Новые серверы стартуют с включённым RAW",
  "New servers start with RAW off": "Новые серверы стартуют с выключенным RAW",
  "A second, WireGuard-free listener that is roughly *6x* faster through the same VK relay. The server keeps its normal WireGuard listener either way, so each user picks per device — but RAW has *no forward secrecy and no replay protection*. This only sets what a NEWLY created server starts with; every server can be switched afterwards.": "Второй слушатель без WireGuard: примерно в *6 раз* быстрее через то же VK-реле. Обычный WireGuard-слушатель остаётся в любом случае, так что пользователь выбирает режим на каждом устройстве — но у RAW *нет forward secrecy и защиты от повтора*. Настройка задаёт только состояние НОВОГО сервера; на каждом сервере режим потом переключается.",
  "row|kind": "тип",
  "row|endpoint": "адрес",
  "row|address": "адрес в ВПН",
  "row|status": "статус",
  "row|handshake": "рукопожатие",
  "row|rate": "скорость",
  "row|transport": "транспорт",
  "val|server": "сервер",
  "val|core": "ядро",
  "val|with": "с",
  "val|turn": "turn",
  "{v1} online": "{v1} в сети",
  "{v1} devices": "Устройств: {v1}",
  "{v1} static": "{v1} статич.",
  "Adopt {v1}": "Принять {v1}",
  "{v1} — start managing it from the panel": "{v1} — начать управлять из панели",
  "Adopt WDTT install · {v1}": "Подключить установку WDTT · {v1}",
  "Adopt interface · {v1}": "Подключить интерфейс · {v1}",
  "down on the node — {v1}": "не работает на ноде — {v1}",
  "Publish port · {v1}": "Опубликовать порт · {v1}",
  "Recreating {v1} gives its {v2} brand-new keys once it's back. Unlock your encryption key now so each fresh config is captured the moment it's rekeyed — then it stays re-viewable in the panel and is served on the users' subscription pages.":
    "После пересоздания {v1} его {v2} получат совершенно новые ключи. Откройте ключ шифрования сейчас, чтобы каждый свежий конфиг сохранился сразу при смене ключей — тогда его можно будет посмотреть в панели, и он попадёт на страницы подписок.",
  "Recreating {v1} — keep this tab open and its 1 device is rekeyed automatically once it's back; otherwise rekey it from its device view. Then hand out the fresh config.":
    "Пересоздаём {v1} — не закрывайте вкладку, и единственному устройству ключи сменятся сами, когда интерфейс поднимется; иначе смените их вручную на странице устройства. Потом раздайте свежий конфиг.",
  "Recreating {v1} — keep this tab open and its {v2} are rekeyed automatically once it's back; otherwise rekey each from its device view. Then hand out the fresh configs.":
    "Пересоздаём {v1} — не закрывайте вкладку, и его {v2} получат новые ключи сами, когда интерфейс поднимется; иначе смените их вручную на странице каждого устройства. Потом раздайте свежие конфиги.",
  "An interface named {v1} already exists on this node.": "Интерфейс с именем {v1} на этой ноде уже есть.",
  "{v1} is already on this node but isn't managed by the panel — Adopt it instead (its keys and devices are kept).":
    "{v1} на ноде уже есть, но панель им не управляет — лучше подключите его (ключи и устройства сохранятся).",
  "DELETE {v1}": "УДАЛИТЬ {v1}",
  "Delete interface · {v1}": "Удалить интерфейс · {v1}",
  "Connection to {v1}": "Связь с {v1}",
  "{v1} isn't reporting — reconnect it before changing this link":
    "{v1} не отвечает — верните связь, прежде чем менять это соединение",
  "{v1} ago": "{v1} назад",
  "Auto ({v1}'s ingress)": "Авто (вход {v1})",
  "Edit {v1} interface · {v2}": "Правка интерфейса {v1} · {v2}",
  "{v1} hasn't reported {v2} yet": "{v1} ещё не сообщила про {v2}",
  "Subscription expired on {v1}": "Подписка истекла {v1}",
  "Subscription is about to expire on {v1}": "Подписка истекает {v1}",
  "Subscription is active until {v1}": "Подписка активна до {v1}",
  "Device expired on {v1}": "Устройство истекло {v1}",
  "Device is about to expire on {v1}": "Устройство истекает {v1}",
  "Device is active until {v1}": "Устройство активно до {v1}",
  "User expired on {v1}": "Пользователь истёк {v1}",
  "User is about to expire on {v1}": "Пользователь истекает {v1}",
  "{v1} gets a fresh QR / config that must be re-distributed.":
    "{v1} получит свежий QR и конфиг — их нужно раздать заново.",
  "Device .{v1}": "Устройство .{v1}",
  "{v1} configs)": "{v1} конфигов)",
  "Edit · {v1}": "Правка · {v1}",
  "Turn configs · {v1}": "Конфиги turn · {v1}",
  "val|device": "устройство",
  "WDTT client apps · {v1}": "Клиенты WDTT · {v1}",
  "CSQTT client apps · {v1}": "Клиенты CSQTT · {v1}",
  "Geolocation: {v1}": "Геолокация: {v1}",
  "TLD .{v1}": "Домен .{v1}",
  "Reset routing · {v1}": "Сброс маршрутов · {v1}",
  "{v1} routed": "{v1} направлено",
  "{v1} rerouted": "{v1} перенаправл.",
  "IP learning is {v1} · click to turn it {v2}": "Запоминание адресов: {v1} · нажмите, чтобы {v2}",
  "val|off": "выкл",
  "val|on": "вкл",
  "resolving…": "определяем…",
  "→ {v1}": "→ {v1}",
  "Cascade — exits via {v1}": "Каскад — выход через {v1}",
  "Linking to {v1} — this interface's traffic resumes once the link is up": "Связываемся с {v1} — трафик этого интерфейса пойдёт, как только поднимется линк",
  "Cascade: relays {v1} out via {v2}": "Каскад: выводит {v1} через {v2}",
  "Looks like {v1} — {v2}": "Похоже на {v1} — {v2}",
  "Edit WDTT server · {v1}": "Правка сервера WDTT · {v1}",
  "Exits via {v1}": "Выход через {v1}",
  "{v1} destination rule(s)": "правил назначения: {v1}",
  "Edit interface · {v1}": "Правка интерфейса · {v1}",
  "interface is down on the node — awg-quick couldn't bring it up: {v1}":
    "интерфейс на ноде не работает — awg-quick не смог его поднять: {v1}",
  "{v1} unmanaged (orphan)": "{v1} без владельца (чужие)",
  " (peak {v1}%)": " (пик {v1}%)",
  "CPU {v1}%": "CPU {v1}%",
  "1 {v1} saturated{v2}": "1 {v1} под нагрузкой{v2}",
  "All {v1} saturated{v2}": "Все {v1} под нагрузкой{v2}",
  "connection table {v1}%": "таблица соединений {v1}%",
  "{v1} of {v2} {v3} saturated{v4}": "{v1} из {v2} {v3} под нагрузкой{v4}",
  " · load {v1}": " · нагрузка {v1}",
  " · iowait {v1}%": " · ждёт диск {v1}%",
  "{v1} saturated": "{v1} под нагрузкой",
  "{v1} can be repaired — click “Fix”": "{v1} можно починить — нажмите «Починить»",
  "stale · {v1}": "молчит · {v1}",
  "{v1} WireGuard": "{v1} WireGuard",
  "{v1} AmneziaWG": "{v1} AmneziaWG",
  "{v1} WDTT": "{v1} WDTT",
  "{v1} {v2}": "{v1} {v2}",
  "Other {v1}": "Ещё {v1}",
  "{v1} needs attention": "{v1} требует внимания",
  "{v1} IPs": "{v1} адресов",
  "{v1} dom": "{v1} доменов",
  "{v1} sites": "{v1} сайтов",
  "packets · {v1} · {v2}": "пакетов · {v1} · {v2}",
  "packets · {v1}": "пакетов · {v1}",
  "none {v1}": "ничего {v1}",
  "connections · {v1}": "соединений · {v1}",
  "Delivered — HTTP {v1}": "Доставлено — HTTP {v1}",
  "Delivery failed: {v1}": "Доставить не удалось: {v1}",
  "val|unreachable": "недоступен",
  "Update requested on {v1} — each node applies it on its next sync.":
    "Обновление запрошено: {v1} — каждая нода применит его при следующей синхронизации.",
  "Couldn't save {v1}": "Не сохранилось {v1}",
  "Couldn't save — {v1}": "Не сохранилось — {v1}",
  "Client configs → {v1}": "Конфиги клиентов → {v1}",
  "val|encrypted": "шифруются",
  "IP learning → {v1}": "Память адресов → {v1}",
  "ingress address → {v1}": "адрес входа → {v1}",
  "mesh subnet → {v1}": "подсеть сети → {v1}",
  "mesh port → {v1}": "порт сети → {v1}",
  "prefix → {v1}": "префикс → {v1}",
  "egress IP → {v1}": "адрес выхода → {v1}",
  "panel IP → {v1}": "адрес панели → {v1}",
  "val|default": "по умолчанию",
  // A bare participle, so it agrees with nothing and reads the same in a row tag and in the fleet popover.
  "in use": "используется",
  // Impersonal «используется» agrees with the LIST, not the count, so it works for any number of nodes.
  "in use on {v1}": "используется на {v1}",
  "A routing rule on this node names this list, so the node already holds it — pinning only decides whether it stays when that rule goes.":
    "Список указан в правиле маршрутизации на этой ноде, поэтому нода его уже держит — закрепление решает только, останется ли он, когда правило уйдёт.",
  // budget-ok: a tooltip — its own bubble, wraps
  "No IP list here — can't enforce in {v1}. Add an IP list, or use Force-DNS / Hybrid-SNI.":
    "Здесь нет списка адресов — в режиме {v1} применить нечего. Добавьте список адресов или включите Force-DNS / Hybrid-SNI.",
  "Filter on {v1}": "Фильтр на {v1}",
  "domains in this list": "доменов в списке",
  "IP ranges in this list": "диапазонов адресов в списке",
  // budget-ok: tooltips — their own bubble, wrap
  "the last update failed ({v1}) — the previous copy is still in use": "последнее обновление не удалось ({v1}) — работает предыдущая копия",
  "The panel couldn't download this list ({v1}). It retries on its own, less often each time.":
    "Панель не смогла скачать этот список ({v1}). Она повторяет попытки сама, каждый раз реже.",
  "The panel is downloading this list — the count appears when it's done": "Панель скачивает этот список — число записей появится, когда закончит",
  "not downloaded": "не скачан",
  "None of this category's lists is in use — their providers are switched off, or it has no lists yet. It blocks nothing until one is.":
    "Ни один список этой категории не используется — их источники выключены или списков ещё нет. Пока не появится хотя бы один, она ничего не блокирует.",
  // the two-panels banner (store.js trackInstance)
  "Two different panels are answering at this address.": "По этому адресу отвечают две разные панели.",
  "Each keeps its own servers, settings and lists, and the page shows whichever one answered — so what you see can change between reloads, and changes saved on the one your servers don't sync to never reach them. Keep the one your servers report to; stop the other.":
    "У каждой свои серверы, настройки и списки, а страница показывает ту, что ответила, — поэтому картина может меняться от перезагрузки к перезагрузке, а изменения, сохранённые в панели, с которой ваши серверы не синхронизируются, до них не доходят. Оставьте ту, с которой синхронизируются ваши серверы, а другую остановите.",
  "{v1} · version {v2} · state {v3} · {v4} · running since {v5}": "{v1} · версия {v2} · данные {v3} · {v4} · работает с {v5}",
  "nodes: {n}, reporting here: {r}": "нод: {n}, синхронизируются сюда: {r}",
  "this page": "эта страница",
  "also answered": "отвечала также",
  "last seen {v1}": "последний ответ {v1}",
  "Offer {v1}": "Давать {v1}",
  "{v1} in the install picker": "{v1} в выборе при установке",
  "Colour for {v1}": "Цвет для {v1}",
  "{v1} is WireGuard-only — its client can't front an AmneziaWG interface":
    "{v1} работает только с WireGuard — его клиент не встанет перед интерфейсом AmneziaWG",
  "Update every deployed {v1} proxy to {v2}": "Обновить все развёрнутые прокси {v1} до {v2}",
  "Server-flag defaults for {v1} (pre-fill new proxies)": "Флаги по умолчанию для {v1} (подставятся новым прокси)",
  "{v1} tag colour": "Цвет метки {v1}",
  "Open {v1}": "Открыть {v1}",
  "{v1} on GitHub": "{v1} на GitHub",
  "{v1}-day TTL)": "срок {v1} дн.)",
  "{v1} turn-proxies forward to this interface": "turn-прокси, ведущих на этот интерфейс: {v1}",
  "Invalid address for {v1}.": "Неверный адрес для {v1}.",
  "Error: {v1}": "Ошибка: {v1}",
  "{v1} (add)": "{v1} (доб.)",
  "{v1} (address)": "{v1} (адрес)",
  "{v1} (remove)": "{v1} (удаление)",
  "Nothing was changed: {v1}": "Ничего не изменено: {v1}",
  "Delete failed: {v1}": "Удалить не удалось: {v1}",
  "Remove the device from {v1} — those tunnels drop immediately and the client can no longer connect through them.":
    "Убрать устройство с {v1} — эти туннели сразу разорвутся, и клиент больше через них не подключится.",
  "Remove the device from {v1} — that tunnel drops immediately and the client can no longer connect through it.":
    "Убрать устройство с {v1} — туннель сразу разорвётся, и клиент больше через него не подключится.",
  "Change the device's address on {v1} — the config / QR already handed out for those interfaces stops connecting, so you'll need to re-issue and re-distribute them.":
    "Сменить адрес устройства на {v1} — уже розданные конфиги и QR для этих интерфейсов перестанут работать, их придётся перевыпустить и раздать заново.",
  "Change the device's address on {v1} — the config / QR already handed out for that interface stops connecting, so you'll need to re-issue and re-distribute it.":
    "Сменить адрес устройства на {v1} — уже розданный конфиг и QR для этого интерфейса перестанут работать, их придётся перевыпустить и раздать заново.",
  "Remove from {v1}?": "Убрать с {v1}?",
  "Change {v1}?": "Сменить {v1}?",
  "Changing the mesh subnet / port / prefix of {v1} rebuilds all of its node-to-node links with the new settings.":
    "Смена подсети, порта или префикса сети у {v1} пересоберёт все её связи с другими нодами по новым настройкам.",
  "Node settings · {v1}": "Настройки ноды · {v1}",
  // ── restore / migrate (node rebuild) ────────────────────────────────────────────────────────────
  // One verb, two doors. "нода" throughout for the panel's record of the server, "машина" for the
  // physical box it runs on — the whole feature turns on that distinction (one node, two boxes), and
  // Russian sysadmin usage keeps them apart the same way.
  "Restore or migrate": "Восстановить/перенести",
  "Migrate": "Перенести",
  "tag|old box alive": "старый сервер жив",
  "recently": "недавно",
  "Addresses": "Адреса",
  "Run this on the box": "Выполните это на машине",
  "Preparing…": "Подготовка…",
  // budget-ok: sheet-foot buttons, foot has a grow spacer
  "Prepare the command": "Подготовить команду",
  "Prepare the migration": "Подготовить перенос",
  "Roll back to it": "Вернуться на неё",
  "It's gone — forget it": "Её больше нет — забыть",
  "Restore or migrate · {v1}": "Восстановление/перенос · {v1}",
  "Migrate · {v1}": "Перенос · {v1}",
  "The old box · {v1}": "Старая машина · {v1}",
  "couldn't prepare the command": "не удалось подготовить команду",
  "couldn't roll back": "не удалось вернуться",
  "Old box forgotten.": "Старая машина забыта.",
  "Rolled back — the old box resumes on its next sync.":
    "Откат — старая машина вернётся на следующей синхронизации.",
  "Rebuild this node from what the panel holds — a paste-on-the-server command that brings back its interfaces, keys and turn-proxies, on this box or a new one":
    "Пересобрать ноду из того, что хранит панель — команда для вставки на сервере вернёт её интерфейсы, ключи и turn-прокси, на этой машине или на новой",
  "Move this node to another server — the panel gives you a command that rebuilds it there from what it holds":
    "Перенести ноду на другой сервер — панель выдаст команду, которая пересоберёт её там из того, что хранит панель",
  "Forget the old box's token — the badge goes away and this panel keeps the new box":
    "Забыть токен старой машины — плашка исчезнет, панель останется на новой машине",
  "Migrated {v1}. The old server is still running and still serving its devices — it's locked out of this panel by a rotated token, nothing else. Roll back to it in one click, or tell the panel it's gone.":
    "Миграция {v1}. Старый сервер продолжает работать и обслуживать свои устройства — от панели его отрезал только смененный токен, больше ничего. Можно вернуться на него одним кликом или сказать панели, что его больше нет.",
  // Tsplit sentences — the {markers} are split points, so every one of them has to survive translation.
  "This gives you a one-line command to run on the {newbox}. It pulls everything the panel holds for {name} — its interfaces with their original keys and settings, its turn-proxies, its place in the mesh — so the node comes back as itself.":
    "Панель выдаст команду в одну строку для запуска на {newbox}. Она заберёт всё, что панель хранит для {name} — интерфейсы с их исходными ключами и настройками, turn-прокси, место в меше — так что нода вернётся сама собой.",
  // budget-ok: a bolded run INSIDE a notice paragraph (Tsplit), not a label — it wraps with the sentence
  "new box": "новой машине",
  "{name} isn't reporting. This gives you a one-line command that rebuilds it from what the panel holds — run it on the {either}. Either way the node comes back as itself, with its interfaces, keys and turn-proxies.":
    "{name} не отчитывается. Панель выдаст команду в одну строку, которая пересоберёт ноду из того, что хранит панель — выполните её на {either}. В любом случае нода вернётся сама собой: со своими интерфейсами, ключами и turn-прокси.",
  "same box, a damaged one, or a brand-new one": "той же машине, на повреждённой или совсем новой",
  "{name} was migrated {when}. The old box is still running and still serving the devices it had — it simply stopped syncing with this panel. Nothing on it was changed.":
    "{name} перенесена {when}. Старая машина продолжает работать и обслуживать доставшиеся ей устройства — она просто перестала синхронизироваться с этой панелью. На ней ничего не менялось.",
  // the outcome of an arming — what comes back, what does not, and what it costs
  // WDTT/csqtt are declarative — the panel ships their config every sync and their users come from the
  // roster — so the honest line is a reassurance, not a warning. "сами" carries that better than a passive.
  "The old box keeps running and keeps serving its devices — it just stops syncing here. One click rolls this panel back to it, from the badge on the node, for as long as you keep it.":
    "Старая машина продолжает работать и обслуживать свои устройства — она лишь перестаёт синхронизироваться здесь. Пока она у вас есть, панель возвращается на неё одним кликом — с плашки на ноде.",
  "No rollback point was kept: this node wasn't reporting, so there was nothing running to roll back to. The command below is the way back.":
    "Точка отката не сохранена: нода не отчитывалась, возвращаться было не на что. Путь назад — команда ниже.",
  "The node's current token stops working immediately — so if the box is only briefly unreachable rather than broken, wait for it instead. The command below is then the only way it gets back in.":
    "Текущий токен ноды перестанет работать сразу же — если машина просто ненадолго недоступна, а не сломана, лучше дождаться её. Иначе вернуться в панель она сможет только по команде ниже.",
  "This node is reporting, so the box it runs on now is left alone: it keeps running, keeps its devices connected, and only stops syncing with this panel. You can roll back to it in one click until you tell the panel it's gone.":
    "Нода отчитывается, поэтому машину, на которой она работает сейчас, никто не трогает: она продолжит работать, устройства на ней останутся подключёнными, прекратится только синхронизация с этой панелью. Вернуться на неё можно одним кликом — пока вы не скажете панели, что её больше нет.",
  "Nothing is destroyed and nothing is sent to either box — the panel can only hand you a command to run. Prepare it, then run it on the new server.":
    "Ничего не уничтожается и ни на одну из машин ничего не отправляется — панель может только выдать команду. Подготовьте её и выполните на новом сервере.",
  "Transferred here from {v1} {v2}. Anything from before that — its history, its stored baselines — is still on that panel.":
    "Передана сюда из {v1} {v2}. Всё, что было до этого — история, сохранённые слепки — осталось на той панели.",
  "Transferred here from {v1} {v2}, where it was called «{v3}». Anything from before that — its history, its stored baselines — is still on that panel.":
    "Передана сюда из {v1} {v2}, там она называлась «{v3}». Всё, что было до этого — история, сохранённые слепки — осталось на той панели.",
  "Rotate token — and get a one-line command that fixes only the credential":
    "Сменить токен — и получить команду, которая чинит только его",
  "Only fix the credential — no re-install":
    "Починить только токен — без переустановки",
  "Run this when the node is healthy and only its token is wrong — after a rotate that landed somewhere unexpected, say. It changes the token and restarts the node; it installs nothing, touches no interface, and leaves the panel address and TLS settings exactly as they are.":
    "Выполните это, если с нодой всё в порядке и неверен только токен — например, после смены токена не на той ноде. Команда меняет токен и перезапускает ноду: ничего не устанавливает, интерфейсы не трогает, адрес панели и настройки TLS оставляет как есть.",
  "no record here — neither it nor its {v1} come back":
    "нет записи в панели — не вернётся ни он, ни его {v1}",
  "no record here — it does not come back":
    "нет записи в панели — не вернётся",
  "no record here — it comes back only if the box's own configuration recreates it":
    "нет записи в панели — вернётся, только если его пересоздаст конфигурация самой машины",
  "the panel never captured a config for it — it can only be recreated fresh":
    "панель не сохранила его конфигурацию — только создать заново",
  "unknown fork or unreadable bind — re-add this proxy by hand":
    "неизвестный форк или нечитаемый bind — добавьте прокси заново вручную",
  "no usable escrow for its identity — it comes back holding, and recreating it re-keys every user":
    "нет рабочего эскроу для его идентичности — вернётся в ожидании, а пересоздание сменит ключ всем пользователям",
  "no escrow and no key backup — it comes back with a new key, so its clients re-import":
    "нет ни эскроу, ни резервной копии ключа — вернётся с новым ключом, клиентам понадобится новый конфиг",
  "its escrowed key opens for nobody — re-seal it before the box is wiped":
    "его ключ в эскроу никто не может открыть — перезапечатайте до того, как машину сотрут",
  "Accept the node's new key instead of restoring the original — you'll re-distribute every QR.":
    "Принять новый ключ ноды вместо восстановления исходного — QR придётся раздать заново.",
  "*The box no longer holds the original key* (it was re-created), but your *Encryption Vault does* — restore it from there and every existing config keeps working.":
    "*На машине исходного ключа больше нет* (её пересоздали), но *он есть в хранилище шифрования* — восстановите оттуда, и все существующие конфиги продолжат работать.",
  "tag|needs the vault":
    "нужно хранилище",
  "The node is waiting rather than minting a new key: unlock the Encryption Vault and restore this interface, and every existing client config keeps working":
    "Нода ждёт, а не создаёт новый ключ: разблокируйте хранилище шифрования и восстановите интерфейс — все существующие конфиги клиентов продолжат работать",
  "waiting for the Encryption Vault — its original key is escrowed":
    "ждёт хранилище шифрования — исходный ключ в эскроу",
  "Restore from the vault":
    "Восстановить из хранилища",
  "Puts the original key back from your Encryption Vault — existing clients keep working, no re-distribution.":
    "Вернёт исходный ключ из хранилища шифрования — существующие клиенты продолжат работать, ничего раздавать заново не нужно.",
  "tag|migrating":
    "переезжает",
  "This node is being migrated — it comes back with this interface as it was. Nothing to do until it reports.":
    "Нода переезжает — интерфейс вернётся таким, каким был. Пока она не отчитается, делать ничего не нужно.",
  "This node is being migrated — the server comes back with it.":
    "Нода переезжает — сервер вернётся вместе с ней.",
  "This node is being migrated — its mesh links are rebuilt automatically":
    "Нода переезжает — связи в меше пересоберутся сами",
  "it comes back with the node — nothing to do":
    "вернётся вместе с нодой — делать ничего не нужно",
  "it comes back with the node":
    "вернётся вместе с нодой",
  "its identity is escrowed — it comes back unchanged, no user re-imports":
    "идентичность в эскроу — вернётся без изменений, пользователям не нужен новый конфиг",
  "Network":
    "Сеть",
  "Panel settings → Network":
    "Настройки панели → Сеть",
  "{v1} — ingress":
    "{v1} — вход",
  "How other nodes, clients and turn-proxy links reach *{v1}*.":
    "Как другие ноды, клиенты и ссылки turn-прокси попадают на *{v1}*.",
  "This is the host in every client config and turn-proxy link for this node. Prefer a hostname: moving the box then costs one DNS change, and nothing a client already holds has to be re-issued.":
    "Это тот хост, который попадает в каждый клиентский конфиг и в каждую ссылку turn-прокси этой ноды. Лучше указать имя хоста: тогда переезд машины стоит одной записи DNS, и ничего из того, что уже есть у клиентов, переиздавать не придётся.",
  "No nodes yet — enroll a node to configure how it is reached and how it exits.":
    "Нод пока нет — заведите ноду, чтобы настроить вход и выход.",
  "Listen (local)":
    "Слушает (локально)",
  "Mesh links":
    "Связи в меше",
  "comes back without its {v1}":
    "вернётся без параметра {v1}",
  "Accounts for calls": "Аккаунты для звонков",
  "its device was set up on the server by hand — on a new server, set it up again":
    "его интерфейс настроен на сервере вручную — на новом сервере настройте его заново",
  "the panel knows only its name — on a new server, add it again":
    "панель знает только его имя — на новом сервере добавьте его заново",
  "a new server gets a new Cloudflare account, so another address":
    "новый сервер получит новый аккаунт Cloudflare, а с ним другой адрес",
  "a new server gets a new Cloudflare account, so another address — the old account can be put back in the exit's settings":
    "новый сервер получит новый аккаунт Cloudflare, а с ним другой адрес — прежний аккаунт можно вернуть в настройках выхода",
  "signed in to Dion — on a new server, sign in again": "выполнен вход в Dion — на новом сервере войдите заново",
  "signed in to VK — on a new server, sign in again": "выполнен вход в VK — на новом сервере войдите заново",
  "forwards to {v1}, which is not coming back":
    "ведёт на {v1}, а он не вернётся",
  "The node runs this interface, but this panel holds no record of it: nothing here manages its devices or its settings, and a rebuild can't bring it back. Adopt it from Create new interface, giving it this exact name — the node then adds it to what it manages without touching the devices already on it.":
    "Нода поднимает этот интерфейс, но в панели о нём нет записи: ни устройства, ни настройки отсюда не управляются, и пересборка его не вернёт. Принять его можно через «Создать интерфейс», указав ровно это имя — нода добавит его к тому, чем управляет, не трогая уже подключённые к нему устройства.",
  "MTU":
    "MTU",
  "port":
    "порт",
  "address":
    "адрес",
  "obfuscation":
    "обфускация",
  "What the panel can't bring back":
    "Что панель не сможет вернуть",
  "What comes back as it is":
    "Что вернётся как есть",
  "The configs your users already have keep working — nothing has to be re-sent.":
    "Конфиги, которые уже есть у пользователей, продолжат работать — ничего пересылать не нужно.",
  "Checking what this would do…":
    "Проверяем, что это сделает…",
  "Couldn't check what this would do. The rebuild still works — it reports the same list once it runs.":
    "Не удалось проверить, что это сделает. Восстановление всё равно работает — оно покажет тот же список после запуска.",
  "Rolling back hands this panel back to the old box: its own token starts working again and it picks up on its next sync, devices and all. Whatever you installed on the new box stops syncing instead — nothing on it is touched, and you can migrate again whenever you like.":
    "Откат возвращает панель на старую машину: её собственный токен снова начинает работать, и на следующей синхронизации она подхватывает всё, включая устройства. То, что установлено на новой машине, вместо этого перестаёт синхронизироваться — на ней ничего не трогается, и перенос можно повторить в любой момент.",
  "If the migration went fine and the old server is decommissioned, forget it instead — that only drops the panel's copy of its old token.":
    "Если перенос прошёл нормально и старый сервер выведен из эксплуатации, вместо отката забудьте его — это лишь удалит хранящуюся в панели копию его старого токена.",
  "Rotate token · {v1}": "Смена токена · {v1}",
  "Force remove · {v1}": "Снести · {v1}",
  "Turn-proxy · {v1}": "Turn-прокси · {v1}",
  "No turn-proxy build for this node's architecture{v1} — only amd64 and arm64 are supported.":
    "Для архитектуры этой ноды{v1} сборки turn-прокси нет — поддерживаются только amd64 и arm64.",
  "Version, rollback & server defaults for {v1}": "Версия, откат и умолчания сервера для {v1}",
  "Delete turn-proxy · {v1}": "Удалить turn-прокси · {v1}",
  "Not offered on {v1}": "Не предлагается на {v1}",
  "Saved · {v1} · {v2}": "Сохранено · {v1} · {v2}",
  "Server defaults saved — used when creating new {v1} proxies.":
    "Умолчания сервера сохранены — применятся при создании новых прокси {v1}.",
  "Edit WDTT interface · {v1}": "Правка интерфейса WDTT · {v1}",
  "WDTT fork: {v1}": "Сборка WDTT: {v1}",
  "Users online · {v1}": "Кто в сети · {v1}",
  "val|range": "период",
  "the subscription server's certificate doesn't match {v1}": "сертификат сервера подписок не подходит для {v1}",
  "the subscription server has no certificate for {v1}": "у сервера подписок нет сертификата для {v1}",
  "{v1} and {v2}": "{v1} и {v2}",
  "{v1} — subscribers get a TLS error": "{v1} — у подписчиков будет ошибка TLS",
  "mode → {v1}": "режим → {v1}",
  "{v1} will briefly drop off the mesh (and any cascade/smart traffic routed through it pauses) until every node linked to it pulls the new config and reconnects — usually a few seconds. Other nodes' links to each other are unaffected.":
    "{v1} ненадолго выпадет из сети (и каскадный/умный трафик через неё замрёт), пока каждая связанная с ней нода не заберёт новые настройки и не переподключится — обычно это несколько секунд. Связи других нод между собой не затронуты.",
  "turn-proxy": "turn-прокси",
  "loading…": "загрузка…",
  "with {v1} core": "на ядре {v1}",
  "by {v1} with {v2} core": "от {v1}, ядро {v2}",
  "by {v1}": "от {v1}",
  "{v1} matched by address range (GeoIP / ASN) — works in every mode.":
    "{v1} по диапазону адресов (GeoIP / ASN) — работает в любом режиме.",
  "Held on {v1}": "Держим {v1}",
  "{v1} for {v2}": "{v1} для {v2}",
  "removed ·": "убрано ·",
  "*{v1}* {v2}": "*{v1}* {v2}",
  "*{v1}* unassigned on {v2} on {v3}": "*{v1}* без владельца на {v2} на {v3}",
  "*{v1}* orphan on {v2} ({v3}) on {v4}": "*{v1}* чужих на {v2} ({v3}) на {v4}",
  "connecting…": "подключаемся…",
  "cascade →": "каскад →",
  "linking →": "связь →",
  "No list matches “{q}”.": "Ничего по «{q}».",
  "Add a second step at sign-in using an authenticator app (Google Authenticator, Authy, 1Password…).":
    "Добавьте второй шаг при входе — код из приложения-аутентификатора (Google Authenticator, Authy, 1Password…).",
  "Turn IPs": "Адреса turn",
  "Open Settings": "Открыть настройки",
  "Open menu": "Открыть меню",
  "This node is busy or offline": "Нода занята или не на связи",
  " — turn-proxy actions are disabled until it's reporting again.": " — действия с turn-прокси недоступны, пока она не отзовётся.",
  "Internal port": "Внутренний порт",
  // ── server messages (the panel's own English sentence is the key — see srvText in js/i18n.js) ──
  "couldn't bind {v1} — {v2}": "не удалось занять {v1} — {v2}",
  "Subscriptions need encrypted config storage — turn on 'Keep encrypted configs' first.":
    "Подпискам нужно шифрованное хранение конфигов — сначала включите «Хранить шифрованные конфиги».",
  // ── the panel's own sentences: activity verbs (stored English, translated on display) ──
  "Added deployment": "Добавлено подключение",
  "Adopted from the live interface": "Принято с живого интерфейса",
  "Recorded an interface the node reports": "Интерфейс ноды взят в панель",
  "Recorded a server the node runs": "Сервер ноды взят в панель",
  "Imported peer from an onboarded interface": "Устройство импортировано с принятого интерфейса",
  "Adopted peer": "Устройство принято",
  "Adopting WDTT server": "Подключаем сервер WDTT",
  "Assigned peer": "Устройство назначено",
  "Auto-updating turn-proxy": "Автообновление turn-прокси",
  "Blocked access": "Доступ закрыт",
  "Cancelled interface request": "Запрос интерфейса отменён",
  "Cancelled node removal": "Удаление ноды отменено",
  "Cancelled turn-proxy request": "Запрос turn-прокси отменён",
  "Changed address": "Адрес изменён",
  "Corrected peer address": "Адрес устройства исправлен",
  "Created API token": "Создан токен API",
  "Added app": "Добавлено приложение",
  "Created WDTT peer": "Создано устройство WDTT",
  "Creating interface": "Создаём интерфейс",
  "Deleted peer": "Устройство удалено",
  "Deleted user": "Пользователь удалён",
  "Deleted webhook": "Вебхук удалён",
  "Deleting interface": "Удаляем интерфейс",
  "Disabled two-factor auth": "Двухфакторный вход выключен",
  "Edited peer config": "Конфиг устройства изменён",
  "Enabled subscription": "Подписка включена",
  "Enabled two-factor auth": "Двухфакторный вход включён",
  "Enrolled node": "Нода подключена",
  "Enrolled failover node": "Подключена нода-зеркало",
  "Detached failover node": "Нода-зеркало отсоединена",
  "Re-syncing failover interfaces": "Пересинхронизируем интерфейсы зеркала",
  "peers kept on {v1}": "пиры остались на {v1}",
  "peers kept on {v1}; copies removed: {v2}": "устройства остались на {v1}; копии удалены: {v2}",
  "{v1}'s key for {v2} is not in the vault the panel holds now, so nothing can rebuild it on {v3} — unlock or set up the vault": "Ключа {v1} для {v2} нет в текущем хранилище панели, поэтому восстановить его на {v3} нечем — откройте или настройте хранилище",
  "took over {v1}": "приняла {v1}",
  "took over {v1}; left on {v2}: {v3}": "приняла {v1}; на {v2} остались: {v3}",
  "took over {v1}; old copies removed: {v4}": "приняла {v1}; старые копии удалены: {v4}",
  "took over {v1}; left on {v2}: {v3}; old copies removed: {v4}": "приняла {v1}; на {v2} остались: {v3}; старые копии удалены: {v4}",
  "{v1} is a failover node: it mirrors {v2} and is read-only — edit {v2}, or detach it first": "{v1} — нода-зеркало: она повторяет {v2} и доступна только для чтения. Меняйте {v2} или сначала отсоедините зеркало",
  "{v1} cannot have a failover node yet — the preview says why": "У {v1} пока не может быть зеркала — причины в предпросмотре",
  "{v1} is not reporting: removing the copies on {v2} would delete the only one running — move the devices to {v2} instead":
    "{v1} не выходит на связь: удалить копии на {v2} — значит удалить единственную работающую. Перенесите устройства на {v2}",
  "{v1} is serving clients: type {v2} to go on": "{v1} обслуживает клиентов: введите {v2}, чтобы продолжить",
  "not a failover node": "это не нода-зеркало",
  "{v1}'s copy of {v2} is not {v3}'s current key — re-sync it first": "Копия {v2} на {v1} — не с текущим ключом {v3}: сначала пересинхронизируйте",
  "{v1} is not reporting — move the devices once it is": "{v1} не выходит на связь — переносите устройства, когда выйдет",
  "Not running on {v1} with {v2}'s key right now: {v3} — move the devices once they are":
    "Сейчас не работают на {v1} с ключом {v2}: {v3} — переносите устройства, когда заработают",
  "Running only on {v1} right now: {v2} — removing the copies there would cut its clients off. Move the devices to {v1}, or keep them once {v3} runs these again":
    "Сейчас работают только на {v1}: {v2} — удаление копий там отключит её клиентов. Перенесите устройства на {v1} или оставьте их, когда {v3} снова их запустит",
  "take_over must be true or false": "take_over должен быть true или false",
  "Add a failover node — a second server that keeps a live copy of this one, ready to take its clients": "Добавить ноду-зеркало — второй сервер с живой копией этой ноды, готовый принять её клиентов",
  "Add failover node": "Добавить зеркало",
  "Add failover node · {v1}": "Зеркало для {v1}",
  "A failover node is a second server that keeps a live copy of {v1}: the same interfaces, WDTT and csqtt servers, turn proxies, keys, ports and devices. If {v1} goes down, point its domain at the failover node and clients reconnect there — nobody re-imports a config.":
    "Нода-зеркало — второй сервер с живой копией {v1}: те же интерфейсы, серверы WDTT и csqtt, turn-прокси, ключи, порты и устройства. Если {v1} упадёт, направьте её домен на зеркало, и клиенты переподключатся туда — никому не нужно заново импортировать конфиг.",
  "being created on {v1}": "создаётся на {v1}",
  "Clients of {v1} dial an IP address, {v2} — a domain change can't move them. Give the interface a domain as its endpoint first.": "Клиенты {v1} подключаются по IP-адресу {v2} — смена домена их не переведёт. Сначала задайте интерфейсу домен в качестве адреса подключения.",
  "Clients of {v1} have no domain to dial — give the interface a domain as its endpoint first.": "У клиентов {v1} нет домена для подключения — сначала задайте интерфейсу домен в качестве адреса подключения.",
  "Couldn't check whether {v1} can have a failover node. Try again in a moment.": "Не удалось проверить, может ли у {v1} быть зеркало. Попробуйте ещё раз чуть позже.",
  "couldn't detach": "не удалось отсоединить",
  "couldn't re-sync": "не удалось пересинхронизировать",
  "Create failover node": "Создать зеркало",
  "Detach": "Отсоединить",
  "Detach · {v1}": "Отсоединить · {v1}",
  "interfaces": "интерфейсы",
  "mesh links": "mesh-связи",
  "Open these UDP ports on the spare server's firewall — clients reach the copies on the same ports": "Откройте эти UDP-порты в файрволе запасного сервера — клиенты подключаются к копиям по тем же портам",
  "A failover node runs only {v1}'s interfaces: remove this one on the server": "Зеркало запускает только интерфейсы {v1}: удалите этот на сервере",
  "Clients of {v1} dial {v2}'s IP address, not a domain: after the move they still dial {v2}, and need new configs to reach {v3}": "Клиенты {v1} подключаются к IP-адресу {v2}, а не к домену: после переноса они по-прежнему подключаются к {v2}, и чтобы попасть на {v3}, им нужны новые конфиги",
  "Couldn't check what this would do. Try again in a moment.": "Не удалось проверить, что это сделает. Попробуйте ещё раз чуть позже.",
  "Detach its failover node before a transfer": "Перед передачей отсоедините её зеркало",
  "For every interface and WDTT or csqtt server {v1} runs as {v2}'s, the devices move to {v1} and {v2}'s copy is removed. Clients that dial a domain keep their configs: point it at {v1}. Use this when {v2} is gone for good.":
    "Для каждого интерфейса и сервера WDTT или csqtt, который {v1} запускает как копию {v2}, устройства переходят на {v1}, а копия на {v2} удаляется. Клиенты, подключающиеся по домену, сохраняют свои конфиги: направьте домен на {v1}. Выбирайте это, если {v2} больше не вернётся.",
  "It is {v1}'s failover node: removing it removes its copies and the devices stay on {v1}. Clients connected here right now lose their connection.":
    "Это зеркало {v1}: при удалении удаляются его копии, а устройства остаются на {v1}. Клиенты, подключённые сюда сейчас, потеряют соединение.",
  "Neither {v1} nor {v2} is reporting — bring one of them back before you move the domain.": "Ни {v1}, ни {v2} не выходят на связь — верните одну из них, прежде чем переносить домен.",
  "Nothing to re-sync: {v1} already runs {v2}'s copies": "Пересинхронизировать нечего: {v1} уже запускает копии {v2}",
  "Put back": "Вернуть",
  "Until you give the failover node its own config for these — a provider's key works on one server only — they carry nothing there: their traffic leaves another way, and a torrent route set through them is blocked": "Пока у зеркала нет своего конфига для этих выходов — ключ провайдера работает только на одном сервере, — на зеркале они ничего не пропускают: их трафик уходит другим путём, а торрент-маршрут через них блокируется",
  "Torrents sent through a device of {v1}'s own are blocked on the failover node": "Торренты, идущие через собственное устройство {v1}, на зеркале блокируются",
  "changed by hand on {v1}'s server: {v2} — put {v3}'s back": "изменено вручную на сервере {v1}: {v2} — верните значение {v3}",
  "not on {v1} yet — a copy needs its key in the vault; if this stays, set up or unlock the vault": "на {v1} ещё нет — для копии нужен её ключ в хранилище; если так и остаётся, настройте или откройте хранилище",
  "the node's default exit": "выход ноды по умолчанию",
  "the node's torrent route": "маршрут торрентов ноды",
  "{v1} keeps a copy of this node: when it goes, {v1} takes over the devices of every interface and WDTT or csqtt server it holds a copy of, and the rest go with this node. To remove this node and its devices on purpose, remove {v1} first.":
    "{v1} держит копию этой ноды: после удаления {v1} примет устройства всех интерфейсов и серверов WDTT и csqtt, копия которых у неё есть, а остальные уйдут вместе с этой нодой. Чтобы удалить ноду вместе с устройствами намеренно, сначала удалите {v1}.",
  "down on {v1} — it is being brought back": "не работает на {v1} — восстанавливается",
  "Failover": "Зеркало",
  "Failover · {v1}": "Зеркало · {v1}",
  "fo|Needs attention": "Требует внимания",
  "fo|Not reporting": "Не на связи",
  "fo|Ready": "Готово",
  "fo|Syncing": "Синхронизируется",
  "fo|Waiting for the vault": "Ждёт хранилище",
  "Handing the keys to {v1}…": "Передаём ключи на {v1}…",
  "its port is still changing": "его порт ещё меняется",
  "Keep the devices on {v1}": "Оставить устройства на {v1}",
  "Move the devices to {v1}": "Перенести устройства на {v1}",
  "Name of the failover node": "Имя ноды-зеркала",
  "needs AmneziaWG 3.1 on {v1} — update that node": "нужен AmneziaWG 3.1 на {v1} — обновите эту ноду",
  "Not possible yet": "Пока невозможно",
  "{v1} has no usable copy of these, so they stay on {v2} with their devices: {v3}":
    "На {v1} нет их пригодной копии, поэтому они остаются на {v2} вместе с устройствами: {v3}",
  "{v1} has a mesh link by this name, so it is not copied there — its clients have only {v2}": "На {v1} уже есть mesh-связь с этим именем, поэтому туда он не копируется — у его клиентов есть только {v2}",
  "the panel holds no confirmed key of {v1}'s for it yet, so the copy on {v2} can't be checked": "у панели пока нет подтверждённого ключа {v1} для него, поэтому копию на {v2} не с чем сверить",
  "{v1} runs it with a different key, and the vault the panel holds can't rebuild {v2}'s — unlock or set up the vault": "{v1} запускает его с другим ключом, а восстановить ключ {v2} из текущего хранилища панели нельзя — откройте или настройте хранилище",
  "Pinned to one of {v1}'s own addresses — on the failover node they leave by its default way out": "Привязаны к собственному адресу {v1} — на зеркале трафик уходит его выходом по умолчанию",
  "Read-only: this node is a copy of {v1} — change {v1} instead": "Только чтение: эта нода — копия {v1}, меняйте {v1}",
  "Re-sync": "Пересинхронизировать",
  "Re-syncing {v1}": "Пересинхронизируем {v1}",
  "Re-sync · {v1}": "Пересинхронизация · {v1}",
  "Serving now: {v1}.": "Сейчас обслуживает: {v1}.",
  "The copies on {v1} are removed and the devices stay on {v2}. {v1} becomes an ordinary node.":
    "Копии на {v1} удаляются, устройства остаются на {v2}. {v1} становится обычной нодой.",
  "A device of {v1}'s own can't be copied: what leaves through these leaves by the failover node's own address": "Собственное устройство {v1} не копируется: трафик через эти выходы уходит с собственного адреса зеркала",
  "Then run the command the panel gives you on the spare server. It follows {v1} from then on: change settings on {v1}, never on the copy.": "Затем выполните на запасном сервере команду, которую выдаст панель. Дальше зеркало повторяет {v1}: меняйте настройки на {v1}, а не на копии.",
  "This node is a read-only copy of {v1}: the same interfaces, WDTT and csqtt servers, turn proxies, keys, ports and devices. Change settings on {v1}; they follow here.":
    "Эта нода — копия {v1} только для чтения: те же интерфейсы, серверы WDTT и csqtt, turn-прокси, ключи, порты и устройства. Меняйте настройки на {v1}, сюда они придут сами.",
  "UDP {v1} is outside {v2}'s declared firewall range — clients can't reach it there": "UDP {v1} вне объявленного диапазона файрвола {v2} — клиенты туда не достучатся",
  "Unlock to hand over the keys": "Откройте хранилище, чтобы передать ключи",
  "{v1} does not point at {v2} — check the record. A proxied record cannot carry WireGuard.": "{v1} не указывает на {v2} — проверьте запись. Проксируемая запись не пропускает WireGuard.",
  "{v1} is an ordinary node now": "{v1} теперь обычная нода",
  "{v1} is not reporting. Point its domain at {v2} so its clients reconnect there.": "{v1} не выходит на связь. Направьте её домен на {v2}, чтобы клиенты переподключились туда.",
  "val|exit": "выход",
  "fill in for failover": "заполнить для зеркала",
  "Fill in for failover": "Заполнить для зеркала",
  "This server needs its own config for this exit before it can take over": "Этому серверу нужна своя конфигурация этого выхода, чтобы он мог подменить основной",
  "A copy of {v1}'s exit. Paste this server's own config from the provider — the same config can't run on two servers. The title and settings follow {v1}.": "Копия выхода {v1}. Вставьте собственную конфигурацию этого сервера от провайдера — одна конфигурация не может работать на двух серверах. Название и настройки следуют за {v1}.",
  "{v1} needs its own dial-in for this exit — create it in {v1}'s exits, and add the router-side settings it shows to the router":
    "{v1} нужен свой входящий выход — создайте его в выходах {v1} и добавьте показанные настройки на роутер",
  "{v1} needs its own config for this exit — a provider's key works on one server only: add a second config from the provider in {v1}'s exits": "{v1} нужна своя конфигурация для этого выхода — ключ провайдера работает только на одном сервере: добавьте вторую конфигурацию от провайдера в выходах {v1}",
  "down on {v1}: {v2}": "не работает на {v1}: {v2}",
  "down on {v1}": "не работает на {v1}",
  "{v1} is not reporting; {v2} is serving its clients — online there now: {v3}.": "{v1} не выходит на связь; её клиентов обслуживает {v2} — сейчас там в сети: {v3}.",
  "{v1} is serving {v2}'s clients — online there now: {v3}.": "Клиентов {v2} обслуживает {v1} — сейчас там в сети: {v3}.",
  "{v1} is not reporting. Point its domain at {v2} ({v3}) so its clients reconnect there.": "{v1} не выходит на связь. Направьте её домен на {v2} ({v3}), чтобы клиенты переподключились туда.",
  "{v1} is serving clients right now: they lose their connection there.": "{v1} сейчас обслуживает клиентов: там они потеряют соединение.",
  "{v1} is waiting for {v2}'s keys. They are sealed to your vault: unlock it, and this browser re-seals each key to {v1} — the panel never sees one.": "{v1} ждёт ключи {v2}. Они запечатаны в вашем хранилище: откройте его, и этот браузер перепечатает каждый ключ для {v1} — панель их не видит.",
  "{v1} keeps a live copy of this node: the same interfaces, WDTT and csqtt servers, turn proxies, keys, ports and devices. If this node goes down, point its domain at {v1} and clients reconnect there.":
    "{v1} держит живую копию этой ноды: те же интерфейсы, серверы WDTT и csqtt, turn-прокси, ключи, порты и устройства. Если эта нода упадёт, направьте её домен на {v1}, и клиенты переподключатся туда.",
  "{v1} keeps a live copy of {v2}": "{v1} держит живую копию {v2}",
  "Failover node of {v1}": "Зеркало ноды {v1}",
  "Has a failover node: {v1}": "Есть зеркало: {v1}",
  "A read-only copy of {v1}. If {v1} goes down, point its domain here.": "Копия {v1} только для чтения. Если {v1} упадёт, направьте её домен сюда.",
  "{v1} keeps a live copy of this node. If this node goes down, point its domain at {v1}.": "{v1} держит живую копию этой ноды. Если эта нода упадёт, направьте её домен на {v1}.",
  "Copy's state: {v1}": "Состояние копии: {v1}",
  "These devices are on this server: copies of {v1}'s, which the panel lists on {v1}. They connect here once {v1}'s domain points here.":
    "Эти устройства уже на этом сервере: копии устройств {v1}, которые панель показывает на {v1}. Они подключатся сюда, как только домен {v1} направят сюда.",
  "This interface is a copy of {v1}'s, listed there: {v2}. Each one is already on this server and connects here once {v1}'s domain points here.": "Этот интерфейс — копия интерфейса {v1}, на {v1} показано: {v2}. Каждое из них уже на этом сервере и подключится сюда, как только домен {v1} направят сюда.",
  "This interface is a copy of {v1}'s. Its devices are listed on {v1}; this server holds none of them yet.":
    "Этот интерфейс — копия интерфейса {v1}. Его устройства показаны на {v1}; на этом сервере их пока нет.",
  "Open it on {v1}": "Открыть на {v1}",
  "its clients dial {v1}, an IP address — a domain change can't move them to {v2}. Give the interface a domain as its endpoint on {v3}.": "его клиенты подключаются к {v1} — это IP-адрес, и смена домена не переведёт их на {v2}. Задайте интерфейсу домен как эндпоинт на {v3}.",
  "its clients dial {v1}, an IP address — a domain change can't move them to {v2}. Give it a domain to listen on, on {v3}.": "его клиенты подключаются к {v1} — это IP-адрес, и смена домена не переведёт их на {v2}. Задайте ему домен для прослушивания на {v3}.",
  "its clients have no domain to dial — a domain change can't move them to {v1}. Give the interface a domain as its endpoint on {v2}.": "у его клиентов нет домена для подключения — смена домена не переведёт их на {v1}. Задайте интерфейсу домен как эндпоинт на {v2}.",
  "its clients dial {v1}, the endpoint of {v2} — an IP address, so a domain change can't move them to {v3}. Give {v2} a domain as its endpoint on {v4}.": "его клиенты подключаются к {v1}, эндпоинту {v2} — это IP-адрес, и смена домена не переведёт их на {v3}. Задайте {v2} домен как эндпоинт на {v4}.",
  "its clients have no domain to dial — a domain change can't move them to {v1}. Give it a domain to listen on, on {v2}.": "у его клиентов нет домена для подключения — смена домена не переведёт их на {v1}. Задайте ему домен для прослушивания на {v2}.",
  "{v1} keeps waiting, and serves nobody on those copies until the vault is unlocked here.": "{v1} продолжит ждать и не будет обслуживать никого на этих копиях, пока здесь не откроют хранилище.",
  "{v1} reports commands that failed — its page says which": "{v1} сообщает о неудавшихся командах — какие, видно на её странице",
  "{v1} runs interfaces or servers the panel doesn't manage — remove them on that server": "на {v1} есть интерфейсы или серверы, которыми панель не управляет, — удалите их на том сервере",
  "{v1} runs it on a different subnet — re-sync it": "{v1} запускает его в другой подсети — пересинхронизируйте",
  "{v1} runs it with a different key — re-sync it": "{v1} запускает его с другим ключом — пересинхронизируйте",
  "{v1} runs {v2} with a key or subnet that isn't {v3}'s. Re-sync deletes those copies on {v1} and builds them again from {v3}; any client connected to them there drops until they are back.": "{v1} запускает {v2} с ключом или подсетью не как у {v3}. Пересинхронизация удалит эти копии на {v1} и соберёт их заново по {v3}; подключённые там клиенты отвалятся, пока копии не вернутся.",
  "Clients of {v1} dial an IP address, {v2} — a domain change can't move them. Give it a domain to listen on first.": "Клиенты {v1} подключаются по IP-адресу {v2} — смена домена их не переведёт. Сначала задайте ему домен для прослушивания.",
  "Clients of {v1} have no domain to dial — give it a domain to listen on first.": "У клиентов {v1} нет домена для подключения — сначала задайте ему домен для прослушивания.",
  "WDTT and csqtt servers": "серверы WDTT и csqtt",
  "turn proxies": "turn-прокси",
  "Turn proxies on {v1} stay either way — remove the ones nothing needs on its page.": "Turn-прокси на {v1} остаются в любом случае — ненужные удалите на её странице.",
  "listen address": "адрес прослушивания",
  "forwards to": "ведёт на",
  "server parameters": "параметры сервера",
  "{v1} can't run turn proxies — turn-proxy management is off there, or there is no build for its CPU": "{v1} не может запускать turn-прокси — управление turn-прокси там выключено или для его процессора нет сборки",
  "not running on {v1} — its logs there say why": "не работает на {v1} — причина в его логах там",
  "being brought in line with {v1}: {v2}": "приводится в соответствие с {v1}: {v2}",
  "{v1} runs turn proxies {v2} doesn't — remove the ones nothing on {v1} needs": "на {v1} есть turn-прокси, которых нет на {v2}, — удалите те, что на {v1} не нужны",
  "{v1} still to copy": "ещё не скопировано: {v1}",
  "waiting for its key — unlock the vault in this browser to hand it over": "ждёт свой ключ — откройте хранилище в этом браузере, чтобы передать его",
  "this node is being transferred to another panel": "эта нода переносится на другую панель",
  "{v1} has a failover node — detach it before a transfer": "У {v1} есть зеркало — отсоедините его перед переносом",
  "this node is a failover node itself": "эта нода сама является зеркалом",
  "this node already has a failover node": "у этой ноды уже есть зеркало",
  "this node has no interfaces to mirror": "у этой ноды нет интерфейсов для зеркала",
  "the panel never captured its configuration — a mirror would miss it": "панель ни разу не сохранила его настройки — в зеркале его не будет",
  "its key is not in the Encryption Vault — set the vault up; the key is sealed on the node's next sync": "его ключа нет в хранилище шифрования — настройте хранилище; ключ запечатается при следующей синхронизации ноды",
  "Fitted mesh link padding to its MTU (live)": "Паддинг связи сети подогнан под её MTU (на лету)",
  "Flagged node for removal": "Нода помечена к удалению",
  "Host update started": "Обновление хоста запущено",
  "Imported WDTT user from adopted server": "Устройство WDTT перенесено с принятого сервера",
  "act|Imported WDTT device from adopted server": "Устройство WDTT перенесено с принятого сервера",
  "Installed turn-proxy": "Установлен turn-прокси",
  "Linked node": "Ноды связаны",
  "Ingress address followed the public IP": "Адрес входа перешёл на новый внешний IP",
  "Servers on Auto moved to the node's address": "Серверы с хостом «Авто» перешли на адрес ноды",
  "RAW-IP turned off: another server has it on this address": "RAW-IP выключен: на этом адресе он уже есть у другого сервера",
  "this node has no address yet — set its ingress address, or enter a host": "у этой ноды пока нет адреса — задайте адрес входа или введите хост",
  "Moving turn-proxy to the ingress address": "Turn-прокси переносится на адрес входа",
  "Could not move turn-proxy to the ingress address": "Не удалось перенести turn-прокси на адрес входа",
  "Removed unused mesh links": "Неиспользуемые меш-линки удалены",
  "{count} · on demand, {nodes}": "{count} · по требованию, {nodes}",
  "Linked more node pairs": "Связаны ещё пары нод",
  "Node uninstalled — kept for re-install": "Нода удалена — оставлена для переустановки",
  "Onboarding interface": "Подключаем интерфейс",
  "Onboarding turn-proxy": "Подключаем turn-прокси",
  "Re-ported mesh links (live)": "Связи сети переведены на новый порт (на лету)",
  "Re-provisioned mesh links": "Связи сети пересобраны",
  "Re-provisioned mesh link": "Меш-линк пересобран",
  "type → {v1}": "тип → {v1}",
  "AWG params changed": "параметры AWG изменены",
  "type → {v1}, AWG params changed": "тип → {v1}, параметры AWG изменены",
  // activity verbs for the rebuild adapter (ev_append writes English; the browser looks the sentence up)
  "Rebuild armed": "Пересборка подготовлена",
  "Rolled back to the superseded box": "Откат на прежнюю машину",
  "Superseded box discarded": "Прежняя машина забыта",
  "Recreate WDTT server (fresh identity)": "Сервер WDTT пересоздан (новые ключи)",
  "Removed WDTT instance": "Сервер WDTT убран",
  "Removed deployment": "Подключение убрано",
  "Removed node": "Нода удалена",
  "Egress reset to direct — its target node was removed": "Выход переключён на прямой — нода назначения удалена",
  "Egress reset to direct — it forwarded to no node at all": "Выход переключён на прямой — каскад не указывал ни на одну ноду",
  "An exit key restore expired without being applied": "Срок восстановления ключа выхода истёк, восстановление не выполнено",
  "Renamed node": "Нода переименована",
  // exit groups (js/exitgroups.js, /api/exit-groups)
  "in order: {v1}": "по порядку: {v1}",
  "evenly: {v1}": "поровну: {v1}",
  "the fastest: {v1}": "самая быстрая из: {v1}",
  "Update {v1} to choose exit groups on it.": "Обновите {v1}, чтобы выбирать на ней группы выхода.",
  "none works": "не работает ни одна",
  "now {v1}": "сейчас {v1}",
  "An exit group that is no longer here": "Группа выхода, которой больше нет",
  "Choose another destination.": "Выберите другое назначение.",
  "New group…": "Новая группа…",
  "Exit groups": "Группы выхода",
  "no nodes in it": "в ней нет нод",
  "Exit group {v1}: none of its nodes can be used from this one — its traffic is stopped.": "Группа выхода «{v1}»: с этой ноды не подходит ни одна нода группы, её трафик остановлен.",
  "Exit group {v1}: none of its nodes can be used from this one — its traffic leaves as if there were no group.": "Группа выхода «{v1}»: с этой ноды не подходит ни одна нода группы, трафик идёт так, будто группы нет.",
  "Exit group {v1} works without {v2} here until one of them gets a different subnet.": "Группа выхода «{v1}» здесь работает без {v2}, пока одной из сторон не дадут другую подсеть.",
  "After that the exit group {v1} has no node left for {v2}: its traffic there stops.": "После этого в группе выхода «{v1}» не останется нод для {v2}: её трафик там остановится.",
  "After that the exit group {v1} has no node left for {v2}: its traffic there leaves as if there were no group.": "После этого в группе выхода «{v1}» не останется нод для {v2}: её трафик там пойдёт так, будто группы нет.",
  "Except the exit group *{v1}*: its traffic is relayed here too, because the link to {v2} is set to Relay.": "Кроме группы выхода *{v1}*: её трафик и здесь идёт через релей, потому что он включён на связи с {v2}.",
  "Exit groups stay on this panel. Over there the traffic sent to them leaves by this node's own address until you choose another way out": "Группы выхода остаются на этой панели. На другой их трафик пойдёт с собственного адреса этой ноды, пока вы не выберете там другой выход",
  "group must be an object": "group: нужен объект",
  "No other node is in this group: its traffic leaves as if there were no group.": "В этой группе нет других нод: трафик идёт так, будто группы нет.",
  "No other node is in this group: its traffic is stopped.": "В этой группе нет других нод: её трафик остановлен.",
  "{v1} has not answered since {when}. The traffic goes back to it by itself once it has worked for 5 minutes.": "{v1} не отвечает, началось: {when}. Трафик сам вернётся на неё, когда она проработает 5 минут.",
  "{v1} does not answer. The traffic goes back to it by itself once it has worked for 5 minutes.": "{v1} не отвечает. Трафик сам вернётся на неё, когда она проработает 5 минут.",
  "No node of this group answers: its traffic leaves as if there were no group.": "Не отвечает ни одна нода группы: трафик идёт так, будто группы нет.",
  "No node of this group answers: its traffic is stopped until one does.": "Не отвечает ни одна нода группы: её трафик остановлен, пока не ответит хотя бы одна.",
  "Exit group {v1}": "Группа выхода «{v1}»",
  "{node} ({what})": "{node} ({what})",
  "leaves by its own default rules": "выпускает по своим правилам",
  "leaves through {v1}": "выпускает через {v1}",
  "leaves by its own address": "выпускает своим адресом",
  "does not answer {v1}": "не отвечает для {v1}",
  "works now for {v1}": "сейчас работает для {v1}",
  "Evenly": "Поровну",
  "The fastest": "Самая быстрая",
  "One node carries everything: the one with the least delay and loss on the way to it. The way from it to the sites is not measured. It changes rarely, only for a node that has been clearly better for 10 minutes, because open connections break at each change. If it stops answering, the next best takes over within about a minute.": "Весь трафик несёт одна нода: та, до которой меньше задержка и потери. Путь от неё до сайтов не меряется. Меняется редко и только на ту, что 10 минут подряд заметно лучше: при каждой смене открытые соединения рвутся. Если она перестала отвечать, примерно за минуту её заменит следующая по скорости.",
  "All of them work at once, and each device has its own node. One person's phone and laptop may show sites different addresses. If a node stops answering, only its devices move to the others within about a minute, and come back once it has worked for 5 minutes.": "Работают все сразу, у каждого устройства своя нода. Телефон и ноутбук одного человека могут показывать сайтам разные адреса. Если нода перестала отвечать, примерно за минуту переходят только её устройства. Обратно вернутся, когда она проработает 5 минут.",
  "No answer from {v1}. Its devices go through the other nodes, and come back by themselves once it has worked for 5 minutes.": "Нет ответа от {v1}. Устройства этой ноды идут через остальные и сами вернутся, когда она проработает 5 минут.",
  "Exit group {v1}: no answer from {v2}, so its devices go through {v3}. They come back by themselves once it has worked for 5 minutes.": "Группа выхода «{v1}»: нет ответа от {v2}, устройства этой ноды идут через {v3}. Вернутся сами, когда она проработает 5 минут.",
  "In order": "По порядку",
  "The first node that works, from the top, carries everything. If it stops answering, the traffic moves to the next one within about a minute, and goes back once the first has worked for 5 minutes. Open connections break at each move.": "Весь трафик несёт первая живая нода сверху. Если она перестала отвечать, примерно за минуту трафик переходит на следующую. Обратно вернётся, когда первая проработает 5 минут. При каждом переходе открытые соединения рвутся.",
  "Give the group a name": "Дайте группе название",
  "Add at least one node": "Добавьте хотя бы одну ноду",
  "Delete the group {v1}?": "Удалить группу «{v1}»?",
  "Nothing uses it. The nodes in it stay as they are.": "Её никто не использует. Ноды из неё останутся как есть.",
  "Exit group": "Группа выхода",
  "New exit group": "Новая группа выхода",
  "Choose another way out there first": "Сначала выберите там другой выход",
  "Move up": "Выше",
  "Move down": "Ниже",
  "Remove from the group": "Убрать из группы",
  "Add a node": "Добавить ноду",
  "Only these nodes. A new node never joins by itself.": "Только эти ноды. Новые ноды сами сюда не попадают.",
  "How a node is chosen": "Как выбирать ноду",
  "If none works": "Если не работает ни одна",
  "The group's traffic stops until one of its nodes works again.": "Трафик группы остановится, пока не заработает хотя бы одна.",
  "As if there were no group": "Как без группы",
  "The traffic takes the default exit of the node the device is connected to. If none is set, it leaves by the node's own address.": "Трафик пойдёт через выход по умолчанию той ноды, к которой подключено устройство. Если он не задан, трафик уйдёт с адресом самой ноды.",
  "Used by {v1}. A change here applies to all of them.": "Используют: {v1}. Изменение подействует на всех.",
  "Several nodes under one name. If one stops working, the traffic moves to another by itself. A group is chosen wherever a node is: in a rule, for an interface, in a node's default exit.": "Несколько нод под одним названием. Если одна перестала работать, трафик сам переходит на другую. Группу выбирают там же, где ноду: в правиле, для интерфейса, в выходе ноды по умолчанию.",
  "Used by {v1}.": "Используют: {v1}.",
  "Not used yet.": "Пока не используется.",
  "Traffic that came from a node of this group skips this rule — it would go back where it came from.": "Трафик, пришедший с ноды этой группы, пропускает это правило: иначе он вернулся бы туда, откуда пришёл.",
  "It leaves the exit groups it is in: {v1}. Their traffic goes through the other nodes of each.": "Она уйдёт из групп выхода, в которых состоит: {v1}. Их трафик пойдёт через остальные ноды каждой группы.",
  "No node of the exit group works": "Не работает ни одна нода группы выхода",
  "Exit group switched nodes": "Группа выхода перешла на другую ноду",
  "Removed from exit groups": "Убрана из групп выхода",
  "Deleted exit group": "Группа выхода удалена",
  "Changed exit group": "Группа выхода изменена",
  "Created exit group": "Группа выхода создана",
  "Exit group {v1}: {v2} does not answer, so its traffic goes through {v3}. It goes back by itself once {v2} has worked for 5 minutes.": "Группа выхода «{v1}»: {v2} не отвечает, трафик идёт через {v3}. Вернётся сам, когда {v2} проработает 5 минут.",
  "Exit group {v1}: none of its nodes answers — its traffic leaves as if there were no group until one does.": "Группа выхода «{v1}»: не отвечает ни одна нода, трафик идёт так, будто группы нет, пока не ответит хотя бы одна.",
  "Exit group {v1}: none of its nodes answers — its traffic is stopped until one does.": "Группа выхода «{v1}»: не отвечает ни одна нода, её трафик остановлен, пока не ответит хотя бы одна.",
  "This exit group no longer exists — reload and choose again": "Этой группы выхода больше нет: обновите страницу и выберите заново",
  "Give the exit group a name": "Дайте группе выхода название",
  "An exit group with this name already exists": "Группа выхода с таким названием уже есть",
  "This browser tab is older than the panel — reload it before saving an exit group.": "Эта вкладка старее панели: обновите её, прежде чем сохранять группу выхода.",
  "nodes must be a list of node ids": "nodes: нужен список id нод",
  "A chosen node cannot be in an exit group — reload and choose again": "Выбранная нода не может быть в группе выхода: обновите страницу и выберите заново",
  "Choose at least one node": "Выберите хотя бы одну ноду",
  "Too many exit groups, or too many nodes in one": "Слишком много групп выхода или нод в одной",
  "This exit group is in use — choose another way out there first": "Эта группа выхода используется: сначала выберите там другой выход",
  "Renamed peer": "Устройство переименовано",
  "Renamed user": "Пользователь переименован",
  "Renaming turn-proxy": "Переименовываем turn-прокси",
  "Reset subscription encryption": "Шифрование подписок сброшено",
  "Restarting interface": "Перезапускаем интерфейс",
  "Restore WDTT identity": "Вернуть ключи WDTT",
  "Restored access": "Доступ возвращён",
  "Restoring interface": "Восстанавливаем интерфейс",
  "Revoked API token": "Токен API отозван",
  "Revoked app access": "Доступ приложения отозван",
  "Rotated WDTT password": "Пароль WDTT сменён",
  "Rotated node token": "Токен ноды сменён",
  "Saved webhook": "Вебхук сохранён",
  "Set WDTT instance": "Сервер WDTT задан",
  "Stopping interface": "Останавливаем интерфейс",
  "WDTT proxy": "WDTT-прокси",
  "Adopted new server key on": "Принят новый ключ сервера",
  "Adopted server-edited value": "Принято значение сервера",
  "Deleting turn-proxy": "Удаляем turn-прокси",
  "Editing turn-proxy": "Меняем turn-прокси",
  "Ignoring adoption candidate": "Пропускаем кандидата",
  "Reinstalling WDTT": "Переустанавливаем WDTT",
  "Reinstalling turn-proxy": "Переустанавливаем turn-прокси",
  "Restarting turn-proxy": "Перезапускаем turn-прокси",
  "Restored panel value": "Возвращено значение панели",
  "Take over a container's interface": "Перенимаем интерфейс контейнера",
  "Withdrew a container take-over": "Отозван перенос контейнера",
  "Restoring adoption candidate": "Возвращаем кандидата",
  "Restoring original server key on": "Возвращаем исходный ключ",
  "Rolling back WDTT": "Откатываем WDTT",
  "Rolling back turn-proxy": "Откатываем turn-прокси",
  "Rotating turn-proxy key": "Меняем ключ turn-прокси",
  "Starting turn-proxy": "Запускаем turn-прокси",
  "Stopping turn-proxy": "Останавливаем turn-прокси",
  "Updating WDTT to latest": "Обновляем WDTT до последней",
  "Update requested": "Обновление запрошено",
  "Updated block lists": "Списки блокировок обновлены",
  "Updated interface": "Интерфейс изменён",
  "Updated node": "Нода изменена",
  "Closed its local network (panel setting)": "Локальная сеть ноды закрыта (настройка панели)",
  "Updated panel settings": "Настройки панели изменены",
  "Took the panel's internal port out of its public address": "Внутренний порт панели убран из её публичного адреса",
  "Moved the subscription URL to swg-sub's port": "Адрес подписок перенесён на порт swg-sub",
  "The subscription URL names a port nothing listens on": "Адрес подписок указывает порт, который никто не слушает",
  "{count} unassigned": "отвязано: {count}",
  "{count} · {where}": "{count} · {where}",
  // ── the panel's own sentences: validation and lookup failures ──
  // The exit registry's and the WireGuard profile parser's refusals. They reach the browser as
  // {"error": …} and render through srvText() → T(), so the English sentence is the key like any other.
  "exits must be a list": "выходы должны быть списком",
  "each exit must be an object": "каждый выход должен быть объектом",
  "exit producer must be adopted|imported": "producer выхода должен быть adopted|imported",
  "unknown exit": "неизвестный выход",
  "default_exit must be one of this node's exits": "выход по умолчанию должен быть одним из выходов этой ноды",
  "the dial source must be an IPv4 address on this node":
    "адрес, с которого строится туннель, должен быть адресом IPv4 этой ноды",
  "the exit egress IP must be an IPv4 address": "адрес, с которым уходит трафик, должен быть адресом IPv4",
  "the exit gateway must be an IPv4 address": "шлюз exit'а должен быть адресом IPv4",
  "paste a WireGuard profile for this exit": "вставьте профиль WireGuard для этого выхода",
  "this exit has no stored key to keep — paste the whole profile":
    "у этого выхода нет сохранённого ключа — вставьте профиль целиком",
  "that doesn't look like a WireGuard profile": "это не похоже на профиль WireGuard",
  "the profile has no usable PrivateKey": "в профиле нет пригодного PrivateKey",
  "the profile's PresharedKey is not a usable key": "PresharedKey в профиле не похож на ключ",
  "the profile's [Peer] has no usable PublicKey": "в [Peer] профиля нет пригодного PublicKey",
  "the profile has no usable Endpoint": "в профиле нет пригодного Endpoint",
  "the profile has no IPv4 Address (this exit is IPv4-only)":
    "в профиле нет Address для IPv4 (этот выход работает только по IPv4)",
  "the profile's Address is not an IPv4 address": "Address в профиле — не адрес IPv4",
  "the profile's Endpoint contains characters an endpoint cannot have":
    "в Endpoint профиля есть символы, которых в адресе быть не может",
  "routing must be a list of rules": "правила маршрутизации должны быть списком",
  "each routing rule must be an object": "каждое правило маршрутизации должно быть объектом",
  "rule action must be exit|direct|block|dev": "действие правила должно быть exit|direct|block|dev",
  "bad body": "неверное тело запроса",
  "bad cat": "неверная категория",
  "bad cat/tier": "неверная категория или уровень",
  "bad index": "неверный индекс",
  "bad interface name": "неверное имя интерфейса",
  "bad owner/tag/arch": "неверные репозиторий, тег или архитектура",
  "bad snapshot index": "неверный индекс снапшота",
  "binary unavailable": "бинарник недоступен",
  "config not stored": "конфиг не сохранён",
  "empty name": "пустое имя",
  "iface is required": "нужен интерфейс",
  "internal": "внутренняя ошибка",
  "invalid JSON body": "тело запроса — не JSON",
  "invalid node token": "неверный токен ноды",
  "the panel is busy — this sync is skipped, the next one retries": "панель занята — эта синхронизация пропущена, следующая повторит",
  "invalid owner repo": "неверный репозиторий",
  "invalid version tag": "неверный тег версии",
  "invalid service name": "неверное имя службы",
  "invalid service or title": "неверная служба или название",
  "invalid username or password": "неверный логин или пароль",
  "name is required": "нужно имя",
  "name cannot be empty": "имя не может быть пустым",
  "name must be 1–40 chars: letters, digits, - or _": "имя: от 1 до 40 знаков — буквы, цифры, «-» или «_»",
  "no primary listener": "нет основного слушателя",
  "not a WDTT device": "это не устройство WDTT",
  "not resolved yet": "ещё не определено",
  "nothing to update": "обновлять нечего",
  "provider disabled": "поставщик выключен",
  "pubkey is required": "нужен публичный ключ",
  "pubkey is required (reassignment mints a fresh key)": "нужен публичный ключ (при передаче создаётся новый)",
  "start setup first": "сначала запустите настройку",
  "unauthorized": "нет доступа",
  "unknown WDTT fork": "неизвестная сборка WDTT",
  "unknown WDTT instance": "неизвестный сервер WDTT",
  "unknown client": "неизвестный клиент",
  "unknown connection": "неизвестное соединение",
  "unknown node": "неизвестная нода",
  "unknown device": "неизвестное устройство",
  "unknown provider": "неизвестный поставщик",
  "unknown server": "неизвестный сервер",
  "unknown target": "неизвестное назначение",
  "unknown user": "неизвестный пользователь",
  "unknown webhook": "неизвестный вебхук",
  "authentication required": "нужен вход",
  "request signature required": "нужна подпись запроса",
  "request body too large": "тело запроса слишком большое",
  "control characters are not allowed": "управляющие символы недопустимы",
  "current password is incorrect": "текущий пароль неверен",
  "new password must be at least 8 characters": "новый пароль — не меньше 8 знаков",
  "username cannot be empty": "логин не может быть пустым",
  "username cannot contain ':'": "в логине не может быть «:»",
  "login is not enabled": "вход не включён",
  "login is not enabled on this panel": "на этой панели вход не включён",
  "the password file {v1} cannot be read ({v2}) — this panel runs as {v3}, so nobody can sign in and every request is refused. Fix it over SSH or the provider console: chown root:swg {v1}; chmod 640 {v1}; systemctl restart swg-panel-server  (or run swg-passwd to set a new password). If this panel is MEANT to have no login — reached only over an SSH tunnel, say — clear SWG_PANEL_AUTH in its unit instead: blank means no login by design, and an empty file cannot say that.": "файл пароля {v1} не читается ({v2}) — панель работает от пользователя {v3}, поэтому войти не может никто и все запросы отклоняются. Исправьте по SSH или через консоль провайдера: chown root:swg {v1}; chmod 640 {v1}; systemctl restart swg-panel-server  (или запустите swg-passwd, чтобы задать новый пароль). Если панель ДОЛЖНА работать без входа — например, доступна только через SSH-туннель — очистите SWG_PANEL_AUTH в её юните: пустое значение означает «входа нет» намеренно, а пустой файл этого не выражает.",
  "no auth file configured (SWG_PANEL_AUTH unset)": "файл входа не настроен (SWG_PANEL_AUTH не задан)",
  "the password file {v1} is unusable ({v2}), so nobody can sign in and every request is refused. Set a new login on the Docker host: {v3} — the first command writes a new login, the second restarts the panel so it reads it.":
    "файл пароля {v1} непригоден ({v2}), поэтому войти не может никто и все запросы отклоняются. Задайте новый вход на хосте Docker: {v3} — первая команда запишет новый вход, вторая перезапустит панель, чтобы она его прочитала.",
  "the password file {v1} is unusable ({v2}), so nobody can sign in and every request is refused. Set a new login over SSH or the provider console: {v3} — it writes a new login and restarts the panel. If this panel is MEANT to have no login — reached only over an SSH tunnel, say — clear SWG_PANEL_AUTH in its unit instead: blank means no login by design, and an empty file cannot say that.":
    "файл пароля {v1} непригоден ({v2}), поэтому войти не может никто и все запросы отклоняются. Задайте новый вход по SSH или через консоль провайдера: {v3} — команда запишет новый вход и перезапустит панель. Если панель ДОЛЖНА работать без входа — например, доступна только через SSH-туннель — очистите SWG_PANEL_AUTH в её юните: пустое значение означает «входа нет» намеренно, а пустой файл этого не выражает.",
  "enter a valid authenticator or recovery code": "введите код из приложения или запасной код",
  "that code isn't valid": "код не подходит",
  "too many wrong codes — wait {v1} minutes, or sign in with one of your recovery codes":
    "слишком много неверных кодов — подождите {v1} мин. или войдите с запасным кодом",
  "that code isn't valid — check the app and your device clock":
    "код не подходит — проверьте приложение и часы на устройстве",
  "awg_params must be an object": "awg_params должен быть объектом",
  "blocks/step must be integers": "blocks и step должны быть целыми",
  "categories/providers must be objects, removed a list": "categories и providers — объекты, removed — список",
  "egress IP must be an IPv4 address": "адрес выхода должен быть IPv4",
  "egress_mode must be direct|forward|smart|exit": "egress_mode: direct, forward, smart или exit",
  "exit_id must be one of this node's exits": "exit_id должен указывать на один из exit'ов этой ноды",
  "egress_node must be another known node": "egress_node должен быть другой известной нодой",
  "endpoint host must be a bare hostname or IP": "адрес входа — только имя хоста или IP",
  "expiry must be an epoch timestamp or 0": "срок — метка времени epoch или 0",
  "kind must be node|iface|turn": "kind: node, iface или turn",
  "listen and connect must be ip:port": "listen и connect задаются как ip:порт",
  "listen must be ip:port": "listen задаётся как ip:порт",
  "max_passwords must be an integer": "max_passwords должен быть целым",
  "mesh port must be 1–65535 (or blank)": "порт сети — от 1 до 65535 (или пусто)",
  "mesh subnet must be a CIDR (or blank)": "подсеть сети — CIDR (или пусто)",
  "mesh_mode must be auto, full or demand": "mesh_mode: auto, full или demand",
  "mesh_awg_gen must be 2.0, 3.1 or wg": "mesh_awg_gen: 2.0, 3.1 или wg",
  "mesh_awg_gen must be 2.0, 3.1, wg or blank": "mesh_awg_gen: 2.0, 3.1, wg или пусто",
  "mesh_awg must be an object": "mesh_awg должен быть объектом",
  "an AmneziaWG interface needs at least one AmneziaWG parameter — create a WireGuard interface instead": "интерфейсу AmneziaWG нужен хотя бы один параметр AmneziaWG — создайте вместо него интерфейс WireGuard",
  "mesh subnet must be an IPv4 range of /31 or larger (or blank)": "подсеть меша — диапазон IPv4 размером /31 или шире (или пусто)",
  "{v1} holds too few mesh links for this node ({v2} fit, {v3} needed) — choose a larger subnet, or leave it blank to use the panel's": "В подсети {v1} слишком мало места для меш-линков этой ноды (помещается: {v2}, нужно: {v3}) — выберите подсеть шире или оставьте поле пустым, чтобы взять подсеть панели",
  "mtu must be 576–9200": "MTU — от 576 до 9200",
  "mtu out of range (576-9200)": "MTU вне диапазона (576–9200)",
  "mtu must be a number": "MTU должен быть числом",
  "n (AS number) required": "нужен номер AS",
  "order must be a list": "order должен быть списком",
  "port must be 1–65535": "порт — от 1 до 65535",
  "port must be a number": "порт должен быть числом",
  "range must be live|hour|day|week|month": "range: live, hour, day, week или month",
  "range must be live|hour|day|week|month|custom": "range: live, hour, day, week, month или custom",
  "reserved mesh subnet must be a CIDR": "служебная подсеть сети — CIDR",
  "reserved mesh subnet must be an IPv4 range of /31 or larger": "служебная подсеть меша — диапазон IPv4 размером /31 или шире",
  "routing_mode must be kernel|forcedns|sni|sni_kernel": "routing_mode: kernel, forcedns, sni или sni_kernel",
  "subnet must be a CIDR like 10.8.0.0/24": "подсеть — CIDR, например 10.8.0.0/24",
  "vk_links must be a list": "vk_links должен быть списком",
  "wg_addr must be an IPv4 CIDR (e.g. 10.66.70.1/24)": "wg_addr — IPv4 CIDR, например 10.66.70.1/24",
  "wg_port / max_passwords must be integers": "wg_port и max_passwords должны быть целыми",
  "wg_port must be 1-65535": "wg_port — от 1 до 65535",
  "wg_port must be an integer": "wg_port должен быть целым",
  "WAN interface must be a bare device name": "интерфейс WAN — только имя устройства",
  "webhook host must not be a link-local / reserved address":
    "хост вебхука не может быть служебным или link-local адресом",
  "webhook url must start with http:// or https://": "адрес вебхука должен начинаться с http:// или https://",
  "identity path must be an absolute path with no '..' segments": "путь к ключам — абсолютный, без «..»",
  "an absolute .service path is required": "нужен абсолютный путь к .service",
  "an absolute config path is required": "нужен абсолютный путь к конфигу",
  "a fork + owner repo are required (letters, digits, . _ - and one /)":
    "нужны сборка и репозиторий (буквы, цифры, «.», «_», «-» и одна «/»)",
  "interface name is required": "нужно имя интерфейса",
  "interface name is required (no spaces or /)": "нужно имя интерфейса (без пробелов и «/»)",
  "'{v1}' isn't a usable interface name — letters, digits, _ and -, up to 15 characters":
    "«{v1}» не годится как имя интерфейса — буквы, цифры, «_» и «-», до 15 знаков",
  // ── the panel's own sentences: conflicts, address-change flow, WDTT adoption ──
  "Device expiry can't be later than the subscription's expiry ({v1})":
    "Срок действия устройства не может быть позже срока действия подписки ({v1})",
  "Subscription expiry can't be earlier than a device's expiry ({v1})":
    "Срок действия подписки не может быть раньше срока действия устройства ({v1})",
  "a change is still waiting to be confirmed — confirm it on the new address, cancel it, or wait for it to revert":
    "изменение ещё ждёт подтверждения — подтвердите его на новом адресе, отмените или дождитесь отката",
  "a device with this key already exists (use add-target to connect it elsewhere)":
    "устройство с таким ключом уже есть (чтобы подключить его ещё где-то, добавьте подключение)",
  "a sealed identity is required": "нужны запечатанные ключи",
  "a subscription change is already in progress": "изменение подписки уже идёт",
  "an address change is already pending": "смена адреса уже запланирована",
  "an address change is still waiting to be confirmed — confirm it on the new address, cancel it, or wait for it to revert before changing these settings.":
    "смена адреса ещё ждёт подтверждения — подтвердите её на новом адресе, отмените или дождитесь отката, прежде чем менять эти настройки.",
  "an install for this fork+port is already pending": "установка для этой сборки и порта уже запланирована",
  "another device already uses this key": "этот ключ уже занят другим устройством",
  "at least one WDTT target is required": "нужно хотя бы одно назначение WDTT",
  "at least one target is required": "нужно хотя бы одно назначение",
  "bad request signature ({v1})": "неверная подпись запроса ({v1})",
  "confirm must be made on the new address": "подтверждать нужно на новом адресе",
  "confirm must be made on the new console address": "подтверждать нужно на новом адресе консоли",
  "no matching pending console change": "подходящего запланированного изменения консоли нет",
  "no console change to cancel": "отменять нечего — изменений консоли нет",
  "a console address change is still waiting to be confirmed — finish or cancel that first":
    "изменение адреса консоли всё ещё ждёт подтверждения — сначала завершите или отмените его",
  "a change is still waiting to be confirmed — finish or cancel it first":
    "изменение всё ещё ждёт подтверждения — сначала завершите или отмените его",
  "port {v1} is the subscription server's — pick a different, free port for the console":
    "порт {v1} занят сервером подписок — выберите для консоли другой свободный порт",
  "port {v1} is this box's own node loopback endpoint — pick a different, free port for the console":
    "порт {v1} — это loopback-точка собственной ноды этой машины; выберите для консоли другой свободный порт",
  "this panel's container doesn't publish a console port, so a console bound inside it would be unreachable. Re-run the Docker installer to restage docker-compose.yml (it adds the port), then try again.":
    "контейнер этой панели не публикует порт консоли, поэтому консоль, поднятая внутри него, будет недоступна. Перезапустите установщик Docker, чтобы пересобрать docker-compose.yml (он добавит порт), и попробуйте снова.",
  "couldn't bind {v1} — {v2}. If your reverse proxy still owns that port, stop it there first — the panel and the proxy can't both hold it.":
    "не удалось занять {v1} — {v2}. Если порт всё ещё держит ваш обратный прокси, освободите его там: панель и прокси не могут держать один порт вдвоём.",
  "hold on {v1}s — the nodes are still learning the new address so the restart won't strand them":
    "подождите {v1} с — ноды ещё узнают новый адрес, чтобы перезапуск их не отрезал",
  // the recreate guard's refusals — "present" alone is no longer the reason one is declined (T-8)
  "interface is already present and healthy on the node with the key its clients use — nothing to recreate":
    "интерфейс на ноде уже есть, поднят и работает с тем ключом, который используют его клиенты — пересоздавать нечего",
  "interface is up but serving a different server key — restore the key instead (Adopt/Restore on the interface), which keeps every client working":
    "интерфейс поднят, но отдаёт другой ключ сервера — вместо пересоздания восстановите ключ (Принять/Восстановить на интерфейсе): так все клиенты продолжат работать",
  "interface isn't reporting a subnet (is it present and online?)":
    "интерфейс не сообщает подсеть (он вообще есть и поднят?)",
  "its subnet {v1} is already used elsewhere in the fleet ({v2}) — adopting it would black-hole one of them":
    "его подсеть {v1} уже занята во флоте ({v2}) — если принять, один из них останется без трафика",
  "ivk_pub and ivk_priv_by_sk are required to enable escrow": "для депонирования нужны ivk_pub и ivk_priv_by_sk",
  "listen port {v1} is already used by {v2} on this node — pick another port":
    "порт {v1} на этой ноде уже занят: {v2} — выберите другой",
  "need nodes and iface": "нужны ноды и интерфейс",
  "no WDTT instance '{v1}' on node {v2}": "на ноде {v2} нет сервера WDTT «{v1}»",
  "no encrypted config for this device": "у этого устройства нет зашифрованного конфига",
  "no encryption key for this user — set up config encryption first":
    "у этого пользователя нет ключа шифрования — сначала настройте шифрование конфигов",
  "no free addresses across selected nodes": "на выбранных нодах нет свободных адресов",
  "no matching change is waiting to be confirmed": "подходящего изменения на подтверждении нет",
  "the change expired while the new address was being checked — nothing was changed": "изменение истекло, пока проверялся новый адрес, — ничего не изменено",
  "no matching pending change": "подходящего запланированного изменения нет",
  "no pending drift for that setting": "по этой настройке расхождений нет",
  "no saved config for that interface — cannot recreate": "сохранённого конфига интерфейса нет — пересоздать нельзя",
  "no subnet info in snapshot": "в снапшоте нет данных о подсети",
  "no turn-proxy build for this node's architecture ({v1}) — forks publish amd64/arm64 only":
    "для архитектуры этой ноды ({v1}) сборки turn-прокси нет — публикуются только amd64 и arm64",
  "node and fork required": "нужны нода и сборка",
  "node and iface required": "нужны нода и интерфейс",
  "node and peer required": "нужны нода и пир",
  "node has not reported yet (is swg-noded running?)": "нода ещё не отчиталась (swg-noded запущен?)",
  "owner or service required": "нужен репозиторий или служба",
  "the device's IP is already inside the interface subnet — nothing to correct":
    "адрес устройства и так внутри подсети интерфейса — исправлять нечего",
  "the device already has a connection on that node/interface": "у устройства уже есть подключение на этой ноде и интерфейсе",
  "the device has no such connection": "у устройства нет такого подключения",
  "the device has no connection on that node/interface": "у устройства нет подключения на этой ноде и интерфейсе",
  "the device is assigned to a user — unassign it first": "устройство привязано к пользователю — сначала отвяжите его",
  "the device is not assigned to this user": "устройство не принадлежит этому пользователю",
  "port {v1} is already used by {v2} on this node — pick another port":
    "порт {v1} на этой ноде уже занят: {v2} — выберите другой",
  "salt, sk_by_pw and sk_check are required": "нужны salt, sk_by_pw и sk_check",
  "sealed_identity fields must be strings": "поля sealed_identity должны быть строками",
  "sec (ciphertext) is required": "нужен sec (шифртекст)",
  "set up the encryption key first": "сначала настройте ключ шифрования",
  "switching between a reverse proxy and direct TLS also needs the address to change — direct TLS binds a public address (e.g. 0.0.0.0:443, the port taken from the Public URL); behind a proxy the panel stays on 127.0.0.1:<internal port>. Set the Public URL (and, behind a proxy, the Listen IP/port) to match the new mode, then save.":
    "переход между обратным прокси и прямым TLS требует и смены адреса: с прямым TLS панель слушает публичный адрес (например 0.0.0.0:443, порт берётся из публичного адреса), а за прокси остаётся на 127.0.0.1:<внутренний порт>. Приведите публичный адрес (а за прокси — ещё «IP для подключений» и внутренний порт) к новому режиму и сохраните.",
  "that server's identity (wg-keys.dat) can't be found on the node, so adopting it would break every existing client — point at its key file, or ignore it instead":
    "ключи этого сервера (wg-keys.dat) на ноде не найдены, поэтому после подключения отвалятся все клиенты — укажите файл с ключами или скройте сервер",
  "that version isn't a published build for this fork": "такой версии среди опубликованных сборок этой ветки нет",
  "that version isn't in the rollback cache — the panel has no verified binary for it":
    "этой версии нет в кэше отката — проверенного бинарника у панели нет",
  "the DTLS listen port and the internal WG port must be different":
    "порт DTLS и внутренний порт WG должны различаться",
  "the confirm didn't arrive on the new path {v1} (it came in on {v2}) — open the new address and try again":
    "подтверждение пришло не на новый путь {v1}, а на {v2} — откройте новый адрес и повторите",
  "the previous address is no longer serving — can't cancel instantly":
    "прежний адрес уже не отвечает — мгновенно отменить нельзя",
  "the previous change is still settling ({v1}s) — you can only cancel until it finishes":
    "предыдущее изменение ещё применяется ({v1} с) — до конца можно только отменить",
  "this is the device's only connection — delete the device instead (unassign it first)":
    "это единственное подключение устройства — удаляйте само устройство (сначала отвязав его)",
  "this node already manages a WDTT instance on {v1}": "на {v1} эта нода уже ведёт сервер WDTT",
  "this node doesn't report a WDTT server on {v1} — refresh and try again":
    "нода не сообщает о сервере WDTT на {v1} — обновите и повторите",
  "this server's listen address isn't host:port: {v1}": "адрес прослушивания этого сервера не вида хост:порт: {v1}",
  "this server's tunnel subnet isn't an IPv4 CIDR: {v1}": "подсеть туннеля этого сервера не IPv4 CIDR: {v1}",
  "token_sha and token_by_sk are required": "нужны token_sha и token_by_sk",
  "token_sha, unlock_by_sk and token_by_sk are required": "нужны token_sha, unlock_by_sk и token_by_sk",
  "too many ignored interfaces on this node": "на этой ноде слишком много скрытых интерфейсов",
  "unknown WDTT fork: {v1}": "неизвестная сборка WDTT: {v1}",
  "unlock_by_sk is required": "нужен unlock_by_sk",
  "your proxy has not connected to {v1} yet. Try again; if that doesn't help, set this address in the proxy. Nothing has changed so far.":
    "ваш прокси ещё не подключился к {v1}. Попробуйте ещё раз; если не поможет, укажите этот адрес в прокси. Пока ничего не изменилось.",
  "your reverse proxy is still routing to the old port {v1} — point its upstream at {v2} and reload it, then confirm (nothing was dropped)":
    "обратный прокси всё ещё ходит на старый порт {v1} — укажите в нём {v2}, перечитайте конфиг и подтвердите (ничего не потеряно)",
  "{v1} must be a valid IPv4 address (or blank)": "{v1} должен быть адресом IPv4 (или пустым)",
  "{v1} must be ip:port": "{v1} задаётся как ip:порт",
  "{v1} {v2} is already used by {v3} on this node — pick another port":
    "{v1} {v2} на этой ноде уже занят: {v3} — выберите другой",
  "could not write auth file: {v1}": "не удалось записать файл входа: {v1}",
  "couldn't signal the updater: {v1}": "не удалось разбудить обновлятор: {v1}",
  "duplicate target {v1}": "назначение {v1} повторяется",
  "interface subnet {v1} is invalid": "подсеть интерфейса {v1} неверна",
  "invalid address {v1}": "неверный адрес {v1}",
  "target.{v1} is required": "нужно поле target.{v1}",
  "unknown node {v1}": "неизвестная нода {v1}",
  "unknown node(s): {v1}": "неизвестные ноды: {v1}",
  "{v1} is a system mesh link — not an interface for devices": "{v1} — служебная связь сети, а не интерфейс для устройств",
  // A peer may hold a mix of kinds; these three replace the flat "that's a WDTT interface" refusal.
  "{v1} is a self-contained turn server — add its devices from the device sheet, not by adopting a WireGuard key":
    "{v1} — самодостаточный turn-сервер: устройства для него добавляют из карточки устройства, а не принятием ключа WireGuard",
  "this device has another key now — reopen it":
    "у этого устройства теперь другой ключ — откройте его заново",
  "this device changed since you opened it — reopen it":
    "устройство изменилось, пока окно было открыто, — откройте его заново",
  "base, add, address and remove are lists of node / interface pairs":
    "base, add, address и remove — списки пар «нода / интерфейс»",
  "pubkey and psk are WireGuard keys":
    "pubkey и psk должны быть ключами WireGuard",
  "{v1} needs a client key — this device has none":
    "{v1} нужен клиентский ключ, а у этого устройства его нет",
  "{v1} assigns the client address on connect — it can't be set here":
    "{v1} выдаёт адрес клиенту при подключении — здесь его не задать",
  "nothing to change (send ip and/or overrides)": "нечего менять (передайте ip и/или overrides)",
  "nothing to change (send ip, overrides and/or limits)": "нечего менять (передайте ip, overrides и/или limits)",
  "A speed limit is download and/or upload, or one combined figure": "Ограничение скорости — это загрузка и/или отдача либо одно общее значение",
  "A speed limit must be between 1 and {v1} Mbit/s": "Ограничение скорости должно быть от 1 до {v1} Мбит/с",
  "{v1} is already used on {v2}": "{v1} уже занят на {v2}",
  "kind|bare-metal": "Железо",
  "kind|docker": "Докер",
  "kind|podman": "Подман",
  "Unlock to restore this server's identity": "Разблокируйте, чтобы восстановить личность сервера",
  "This server's original keypair and owner password are escrowed under your encryption key — the panel only ever held the ciphertext. Unlock it to bring the server back exactly as it was, with every existing user config still working.":
    "Исходная пара ключей сервера и пароль владельца хранятся под вашим ключом шифрования — панель держала только шифртекст. Разблокируйте его, чтобы вернуть сервер ровно таким, каким он был: все текущие конфигурации пользователей продолжат работать.",
  "nothing is restored. The server stays down until you unlock the key, or you can Recreate fresh instead — which mints a new server key and makes every user re-import.":
    "ничего не восстановится. Сервер останется выключенным, пока вы не разблокируете ключ; либо пересоздайте заново — тогда будет выпущен новый ключ сервера и всем пользователям придётся переимпортировать ссылку.",
  "take-over failed: {e}": "не удалось взять под управление: {e}",
  "Delivery": "Способ установки",
  // budget-ok: a tooltip on an icon button — its own bubble
  "Switch to {name}": "Переключить на {name}",
  "request failed": "запрос не прошёл",
  "awaiting restore": "ждёт восстановления",
  "save failed": "не сохранилось",
  "start failed": "не запустилось",
  "listen port": "порт прослуш.",
  "node offline": "Нода не на связи",
  "sites caught": "сайтов поймано",
  "none flagged": "ничего нет",
  "partially connected": "— подключение частичное",
  "all events": "все события",
  "both ports": "оба порта",
  "subscription server": "сервер подписок",
  "catalog categories": "категории каталога",
  "never updated": "не обновлялся",
  "This link's AWG params":
    "Параметры AWG этого линка",
  "rotate failed": "смена не прошла",
  "app default": "по умолчанию",
  "check failed": "не проверилось",
  "timed out": "истекло время",
  "unassigned device": "устройство без пользователя",
  "panel nginx server block": "блок server для nginx (панель)",
  "subscription nginx server block": "блок server для nginx (подписки)",

  /* Catalog-authored field text (fork client/server schemas) and the two sheets that render it.
     These arrive from the panel as DATA, so no extractor ever saw them — they are translated the way
     server messages are: the English sentence is the key. Fork names, blocklist providers and protocol
     names are deliberately absent, being proper nouns that render as-is through T()'s fallback. */
  "64 hex chars — must match the FreeTurn client.": "64 hex-символа — должны совпадать с клиентом FreeTurn.",
  "64 hex chars — must match the client app. Changing it breaks every client using the old key.":
    "64 hex-символа — должны совпадать с приложением. Смена ломает всех клиентов со старым ключом.",
  "AEAD the server accepts for WRAP (-wrap-cipher, WINGS-N v2.1.0). any = accept either; or pin one — the client must offer it.":
    "AEAD, который сервер принимает для WRAP (-wrap-cipher, WINGS-N v2.1.0). any = принимать любой; либо закрепить один — клиент должен его предлагать.",
  "Anonymous credential path (-vk-anon-path): vkcalls = the v1.5.x api.vk.me flow that usually SKIPS the captcha (recommended) · legacy = the old path. Needs the LATEST MYSOREZ core.":
    "Путь анонимных учёток (-vk-anon-path): vkcalls = схема api.vk.me из v1.5.x, обычно БЕЗ капчи (рекомендуется) · legacy = старый путь. Нужно САМОЕ НОВОЕ ядро MYSOREZ.",
  "Browser fingerprint": "Отпечаток браузера",
  "Captcha auto-solver": "Авторешатель капчи",
  "Captcha mode": "Режим капчи",
  "Comma-separated DNS resolvers the app uses (Turn.user_dns). Blank = the app's default.":
    "DNS-резолверы приложения через запятую (Turn.user_dns). Пусто = умолчание приложения.",
  "Comma-separated DNS resolvers. Blank = the device's own config DNS (else 1.1.1.1).":
    "DNS-резолверы через запятую. Пусто = DNS из конфига самого устройства (иначе 1.1.1.1).",
  "Comma-separated DNS servers (-dns-servers). Blank = the app's default.":
    "DNS-серверы через запятую (-dns-servers). Пусто = умолчание приложения.",
  "Connections": "Соединения",
  "Credential group size": "Размер группы учёток",
  "Curated": "Подборка",
  "Custom DNS": "Свой DNS",
  "DNS mode": "Режим DNS",
  "Debug logging": "Подробный лог",
  "Default client apps": "Клиентские приложения по умолчанию",
  "Device ID": "ID устройства",
  "Disable obfuscation": "Отключить обфускацию",
  "Extra CLI flags": "Дополнительные флаги CLI",
  "Extra arguments appended to the client command, one per line (e.g. -turn <relay>). Blank = none.":
    "Дополнительные аргументы к команде клиента, по одному в строке (например -turn <релей>). Пусто = нет.",
  "Extra command arguments, one per line — appended to the app's flags (the app's Raw-mode 'Флаги и аргументы'). Blank = none.":
    "Дополнительные аргументы команды, по одному в строке — добавляются к флагам приложения (поле «Флаги и аргументы» в Raw-режиме). Пусто = нет.",
  "Extra flags (raw)": "Дополнительные флаги (как есть)",
  "For rtpopus (WRAP-S) servers: which RTP/Opus profile the app mimics (Turn.obfProfile) — must match the server. auto = the app's default (rtpopus).":
    "Для серверов rtpopus (WRAP-S): под какой профиль RTP/Opus маскируется приложение (Turn.obfProfile) — должен совпадать с сервером. auto = умолчание приложения (rtpopus).",
  "Force manual captcha entry in the app (Turn.manual_captcha). Off = the app's default.":
    "Всегда вводить капчу вручную в приложении (Turn.manual_captcha). Выкл = умолчание приложения.",
  "How many TURN streams share one VK credential group (Turn.creds_group_size, WINGSV_DeX v0.3.0). Blank = the app's default.":
    "Сколько TURN-потоков делят одну группу учёток VK (Turn.creds_group_size, WINGSV_DeX v0.3.0). Пусто = умолчание приложения.",
  "How the MYSOREZ core solves the VK captcha (-captcha-mode): auto = Go smart-captcha solver (recommended) · wv = in-app WebView (NOT wired to feed the token back) · rjs = remote JS.":
    "Как ядро MYSOREZ решает капчу VK (-captcha-mode): auto = решатель smart-captcha на Go (рекомендуется) · wv = WebView внутри приложения (токен обратно НЕ передаётся) · rjs = удалённый JS.",
  "How the app runs the tunnel (Turn.runtime_mode). auto = the app decides; vpn = system VPN; proxy = local proxy.":
    "Как приложение поднимает туннель (Turn.runtime_mode). auto = решает приложение; vpn = системный VPN; proxy = локальный прокси.",
  "How the app solves the VK captcha (Turn.captcha_auto_solver): auto = the app's own default (Enhanced) · v2 = Enhanced · v1 = Classic · bypass = solve via vk.me.":
    "Как приложение решает капчу VK (Turn.captcha_auto_solver): auto = собственное умолчание приложения (Enhanced) · v2 = Enhanced · v1 = Classic · bypass = через vk.me.",
  "Link source": "Источник ссылки",
  "MYSOREZ mzrtp obfuscation (-wrap) — needs a password. Off = plain (VK throttles unobfuscated traffic).":
    "Обфускация mzrtp у MYSOREZ (-wrap) — нужен пароль. Выкл = без обфускации (VK режет неприкрытый трафик).",
  "Manual captcha": "Капча вручную",
  "Obfuscation (WRAP)": "Обфускация (WRAP)",
  "Obfuscation key": "Ключ обфускации",
  "Obfuscation profile": "Профиль обфускации",
  "Off = TCP-control (bypasses VK's per-cred allocation-rate throttle — recommended). On only if your network throttles TCP to the relay.":
    "Выкл = управление по TCP (обходит ограничение VK на скорость выдачи по учётке — рекомендуется). Вкл только если ваша сеть режет TCP до релея.",
  "Parallel TURN connections (1–50). The VK TURN Proxy app default is 30.":
    "Параллельные TURN-соединения (1–50). В приложении VK TURN Proxy по умолчанию 30.",
  "Parallel TURN streams (-n). Blank = the app's default (10).":
    "Параллельные TURN-потоки (-n). Пусто = умолчание приложения (10).",
  "Name this connection takes in the FreeTurn app's list (the link's `name`). This setting covers every proxy of this fork, so use {fork}, {host} or {port} to vary it per server — «Frankfurt {port}» becomes «Frankfurt 56009». Blank = the connection title (Settings → Client configs); with none, the app names it itself.":
    "Имя, под которым это подключение попадёт в список приложения FreeTurn (поле `name` в ссылке). Настройка действует на все прокси этого форка, поэтому используйте {fork}, {host} или {port}, чтобы имя отличалось по серверам — «Frankfurt {port}» станет «Frankfurt 56009». Пусто = название подключения (Настройки → Конфиги клиентов), а без него приложение назовёт само.",
  "Name this connection takes in the app's server list (build 179+, which keeps several named servers; older ones ignore it). Importing adds a server under this name and keeps the ones already there. This setting covers every proxy of this fork, so use {fork}, {host} or {port} to vary it per server — «Frankfurt {port}» becomes «Frankfurt 56005». Blank = the connection title (Settings → Client configs); with none, the app names it ServerN.":
    "Имя, под которым это подключение попадёт в список серверов приложения (сборка 179+, где хранится несколько именованных серверов; более старые поле игнорируют). Импорт добавляет сервер с этим именем, уже добавленные остаются. Настройка общая для всех прокси этого форка, поэтому, чтобы имя различалось по серверам, используйте {fork}, {host} или {port} — «Frankfurt {port}» превратится в «Frankfurt 56005». Пусто = название подключения (Настройки → Конфиги клиентов), а без него приложение само назовёт его ServerN.",
  "Pin fresh connections to a specific TURN relay (ip:port). Blank = the VK-returned relay.":
    "Закрепить новые соединения за конкретным TURN-релеем (ip:порт). Пусто = релей, который вернул VK.",
  "Reach the TURN relay over UDP (-udp). On by default in the app.":
    "Ходить к TURN-релею по UDP (-udp). В приложении включено по умолчанию.",
  "Reach the TURN relay over UDP (Turn.use_udp). On by default.":
    "Ходить к TURN-релею по UDP (Turn.use_udp). По умолчанию включено.",
  "Reconnect when the device network changes (Turn.restart_on_network_change). Off = the app's default.":
    "Переподключаться при смене сети на устройстве (Turn.restart_on_network_change). Выкл = умолчание приложения.",
  "Relay transport": "Транспорт до релея",
  "Resolver mode (-dns-mode). auto = the app decides.":
    "Режим резолвера (-dns-mode). auto = решает приложение.",
  "Restart on network change": "Перезапуск при смене сети",
  "Runtime mode": "Режим работы",
  "SRTP mode": "Режим SRTP",
  "Server defaults": "Настройки сервера по умолчанию",
  "Session mode": "Режим сессии",
  "Shared secret the core HKDFs to the AEAD key — must match the client. Required when WRAP is on. Auto-generated.":
    "Общий секрет, из которого ядро выводит ключ AEAD через HKDF — должен совпадать с клиентом. Обязателен при включённом WRAP. Генерируется автоматически.",
  "Solve the VK captcha manually in the app (--manual-captcha).":
    "Решать капчу VK вручную в приложении (--manual-captcha).",
  "Stable device id (-device-id) VK ties the session to. Blank = the core generates one.":
    "Постоянный id устройства (-device-id), к которому VK привязывает сессию. Пусто = ядро сгенерирует само.",
  "Stream/worker count (-n). Blank = the app's default (8).":
    "Количество потоков/воркеров (-n). Пусто = умолчание приложения (8).",
  "Streams": "Потоки",
  "Streams per credential": "Потоков на учётку",
  "Streams sharing one VK credential (-streams-per-cred). Blank = default (10).":
    "Сколько потоков делят одну учётку VK (-streams-per-cred). Пусто = по умолчанию 10.",
  "TLS/HTTP imitation family the relay presents (Turn.browser_fingerprint). auto = random per session.":
    "Под какое семейство TLS/HTTP маскируется релей (Turn.browser_fingerprint). auto = случайно на каждую сессию.",
  "TURN relay override": "Явный TURN-релей",
  "TURN session multiplexing (Turn.session_mode). auto = the app decides; mux shares one session across streams.":
    "Мультиплексирование TURN-сессий (Turn.session_mode). auto = решает приложение; mux = одна сессия на все потоки.",
  "Transport to the TURN relay (-transport, free-turn-proxy v2.1). auto = the app default (udp); tcp helps where UDP is throttled or blocked.":
    "Транспорт до TURN-релея (-transport, free-turn-proxy v2.1). auto = умолчание приложения (udp); tcp помогает там, где UDP режут или блокируют.",
  "Turn off the app's traffic obfuscation (Turn.no_obfuscation). Off = the app's default (obfuscation on).":
    "Отключить обфускацию трафика в приложении (Turn.no_obfuscation). Выкл = умолчание приложения (обфускация включена).",
  "UDP control transport": "Управление по UDP",
  "UDP transport": "Транспорт UDP",
  "Use the VK cookie-auth path instead of anonymous proof-of-work.":
    "Использовать вход VK по cookie вместо анонимного proof-of-work.",
  "VK auth": "Авторизация VK",
  "VK authentication (-vk-auth): anonymous = proof-of-work (recommended) · account = needs a creds bridge the app doesn't provide.":
    "Аутентификация VK (-vk-auth): anonymous = proof-of-work (рекомендуется) · account = нужен мост учётных данных, которого в приложении нет.",
  "VK bypass path": "Путь обхода VK",
  "VK cookie auth": "Авторизация VK по cookie",
  "Verbose app logging (-debug).": "Подробный лог приложения (-debug).",
  "WINGS V worker count (-n). Blank = the app's own default.":
    "Количество воркеров WINGS V (-n). Пусто = собственное умолчание приложения.",
  "WRAP = keyed (the key must match the app's WRAP KEY field); SRTP = keyless.":
    "WRAP = с ключом (ключ должен совпадать с полем WRAP KEY в приложении); SRTP = без ключа.",
  "WRAP cipher": "Шифр WRAP",
  "Which call-link source the app uses: -vk-link = VK Calls · -yandex-link = Yandex.":
    "Какой источник ссылок на звонки использует приложение: -vk-link = Звонки VK · -yandex-link = Яндекс.",
  "Worker threads": "Рабочие потоки",
  "How many TURN streams the qWDTT app opens in all (the qwdtt:// link's `workers`). In its default VK Teams mode: 9–54, rounded down to a multiple of 9. In «Ссылки VK» mode: up to 27 per VK link and 162 at most; signed in to a VK account, the app uses its own per-link setting instead. Blank = the app's default.":
    "Сколько всего TURN-потоков открывает приложение qWDTT (параметр `workers` в ссылке qwdtt://). В режиме «VK Teams» (по умолчанию) — от 9 до 54, с округлением вниз до кратного 9. В режиме «Ссылки VK» — до 27 на одну ссылку VK и не больше 162; со входом в аккаунт VK приложение берёт свою настройку на ссылку. Пусто = умолчание приложения.",
  "Workers": "Воркеры",
  "Wrap key": "Ключ WRAP",
  "off": "выкл",
  "on": "вкл",
  "rtpopus* dress the traffic as an RTP/Opus call; none = plain. Must match the FreeTurn client.":
    "rtpopus* маскируют трафик под звонок RTP/Opus; none = без маскировки. Должно совпадать с клиентом FreeTurn.",
  "{v1} users will be offered nothing for this server":
    "Пользователям {v1} для этого сервера ничего не предложат",
  "{v1} users will be offered {v2}": "Пользователям {v1} предложат {v2}",


  /* Client-artifact text from turn-artifacts.js — the label on a config panel and the hint under it.
     That file is a plain script shared with the subscription page, so it cannot call T(); the panel
     translates what it renders, the way it does for catalog and server sentences. The label is composed
     there from a fork and an author, so it arrives as parts and goes through the placeholder key below. */
  "CSQTT (csqtt://connect)": "CSQTT (csqtt://connect)",
  "MRTT (mrtt://)": "MRTT (mrtt://)",
  "Open the mrtt:// link in the MRTT app, or scan the QR.":
    "Откройте ссылку mrtt:// в приложении MRTT или отсканируйте QR.",
  "Open the csqtt:// link in your csqtt app, or paste it in.":
    "Откройте ссылку csqtt:// в своём csqtt-приложении или вставьте её туда.",
  "Open the link on the iPhone (or VK TURN Proxy → Settings → Import from connection link) to import in WRAP-A mode.":
    "Откройте ссылку на iPhone (или VK TURN Proxy → Настройки → Импорт из ссылки подключения), чтобы импортировать в режиме WRAP-A.",
  "Open the link on the iPhone (or VK TURN Proxy → Settings → Import from connection link) to import in csqtt mode. It needs VK TURN Proxy build 364 or newer — an older build imports it as a WireGuard server without keys.":
    "Откройте ссылку на iPhone (или VK TURN Proxy → Настройки → Импорт из ссылки подключения), чтобы импортировать в режиме csqtt. Нужна сборка VK TURN Proxy 364 или новее — более старая импортирует ссылку как сервер WireGuard без ключей.",
  "Open the link on the iPhone (or VK TURN Proxy → Settings → Import from connection link) to import in csqtt mode. It needs VK TURN Proxy build 486 or newer — an older build adds it as a csqtt 2.1 server, which does not connect.":
    "Откройте ссылку на iPhone (или VK TURN Proxy → Настройки → Импорт из ссылки подключения), чтобы импортировать в режиме csqtt. Нужна сборка VK TURN Proxy 486 или новее — более старая добавит сервер как csqtt 2.1, и он не подключится.",
  "Open the link on the iPhone (or the app's Settings → Import from connection link) to import into the VK TURN Proxy app.":
    "Откройте ссылку на iPhone (или Настройки приложения → Импорт из ссылки подключения), чтобы импортировать в VK TURN Proxy.",
  "Paste the wdtt:// link into PWDTT — «Добавление VK профиля».":
    "Вставьте ссылку wdtt:// в PWDTT — «Добавление VK профиля».",
  "Scan the QR or open the qwdtt:// link in the qWDTT app (Android) or PWDTT (desktop).":
    "Отсканируйте QR или откройте ссылку qwdtt:// в приложении qWDTT (Android) или PWDTT (десктоп).",
  "Scan the QR or open the wdtt:// link in TARVIS.":
    "Отсканируйте QR или откройте ссылку wdtt:// в TARVIS.",
  "Scan the QR or open the wdtt:// link in the WDTT app (Android) or PWDTT (desktop).":
    "Отсканируйте QR или откройте ссылку wdtt:// в приложении WDTT (Android) или PWDTT (десктоп).",
  "Scan the QR with the FreeTurn app (hackdiaz-dev/turn-proxy-android), or paste the freeturn:// link — it carries the VK call link and the whole config.":
    "Отсканируйте QR приложением FreeTurn (hackdiaz-dev/turn-proxy-android) или вставьте ссылку freeturn:// — она несёт ссылку на звонок VK и всю конфигурацию.",
  "Scan the QR with the WINGS V app, or paste the wingsv:// link (Settings → import from link).":
    "Отсканируйте QR приложением WINGS V или вставьте ссылку wingsv:// (Настройки → импорт из ссылки).",
  "This server needs a separate client binary. Scan the QR or import .conf into WireGuard/AmneziaWG, then run the client alongside it:":
    "Этому серверу нужен отдельный клиентский бинарник. Отсканируйте QR или импортируйте .conf в WireGuard/AmneziaWG, а затем запустите клиент рядом:",
  "WDTT via PWDTT (desktop · wdtt:// base64) by ildarmaga":
    "WDTT через PWDTT (десктоп · wdtt:// base64) от ildarmaga",
  "WDTT via VK TURN Proxy (iOS · WRAP-A) by anton48": "WDTT через VK TURN Proxy (iOS · WRAP-A) от anton48",
  "CSQTT via VK TURN Proxy (iOS) by anton48": "CSQTT через VK TURN Proxy (iOS) от anton48",
  "WDTT via WDTT app (Android · WRAP)": "WDTT через приложение WDTT (Android · WRAP)",
  "WDTT via TARVIS (wdtt://connect)": "WDTT через TARVIS (wdtt://connect)",
  "MRTT via Rawline (rawline://add)": "MRTT через Rawline (rawline://add)",
  "CSQTT via Rawline (rawline://add)": "CSQTT через Rawline (rawline://add)",
  "WDTT via Rawline (rawline://add)": "WDTT через Rawline (rawline://add)",
  "Open the link in Rawline / RawlineMobile, or scan the QR.":
    "Откройте ссылку в Rawline / RawlineMobile или отсканируйте QR.",
  "WDTT via qWDTT (Android · qwdtt://)": "WDTT через qWDTT (Android · qwdtt://)",
  "{v1} via {v2} ({v3}) by {v4}": "{v1} через {v2} ({v3}) от {v4}",
  "{v1} — opens with one tap": "{v1} — открывается в одно касание",
  "{v1} — scans a QR code": "{v1} — сканирует QR-код",
  "{v1} — imports a pasted link": "{v1} — импортирует скопированную ссылку",

  // ── T-10 · Transfer: this node moves to ANOTHER PANEL, and the server itself is not touched ─────
  // "Передача" (handover), never "миграция" — Migrate already owns that word here and means the opposite
  // thing (a new box, the same panel). The distinction is the whole feature, so it is carried by the verb.
  "Transfer": "Передать",
  "Transfer · {v1}": "Передача · {v1}",
  "Transfer to {v1}": "Передать на {v1}",
  "Transferring…": "Передаём…",
  "Check the other panel": "Проверить ту панель",
  "Hand this node to another panel — the box keeps running exactly as it is and starts syncing there instead":
    "Передать ноду другой панели — сервер продолжает работать как есть и начинает синхронизироваться с ней",
  "This hands {name} to another panel. The server itself is {untouched} — same box, same interfaces, same addresses — it just starts syncing over there. Its users, their devices and their stored configs go with it.":
    "{name} переходит к другой панели. Сам сервер {untouched} — та же машина, те же интерфейсы, те же адреса — он просто начинает синхронизироваться с новой панелью. Его пользователи, их устройства и сохранённые конфиги уезжают вместе с ним.",
  "not touched at all": "не трогаем вообще",
  "Reached {v1} — over plain HTTP. Everything in this transfer, the other panel's token included, crosses unencrypted, and the node will dial it the same way.":
    "Связь с {v1} есть, но по обычному HTTP. Всё, что уходит при передаче, включая токен той панели, идёт незашифрованным — и нода будет обращаться туда так же.",
  "Reached {v1} — its certificate is publicly trusted, and the node will check the same thing before it moves.":
    "Связь с {v1} есть, сертификат подтверждён публичным CA — нода перед переездом проверит то же самое.",
  "Reached {v1}. Its certificate is self-signed, so the node will accept it only if it presents the exact certificate this panel just saw.":
    "Связь с {v1} есть. Сертификат самоподписанный, поэтому нода примет её, только если та предъявит ровно тот сертификат, который сейчас увидела эта панель.",
  "couldn't reach that panel": "нет связи с той панелью",
  "the transfer didn't start": "передача не началась",

  // The two boxes. Order matters: what STAYS is first, because it is the half nobody would think to ask
  // about — nothing here disconnects a user, and all of it is invisible until someone needs it.
  "Devices on the panel-wide call link — the other panel resolves its own":
    "Устройства на общей ссылке панели — та панель подставит свою",
  "Never set up through this panel — nothing to hand over":
    "Никогда не создавалось через эту панель — передавать нечего",
  "The links your users already hold carry this panel's subscription address. If the other panel's is different, send them their links from there — or point this address at that panel, and the old links keep working":
    "Ссылки, которые уже есть у ваших пользователей, ведут на адрес подписок этой панели. Если у той панели он другой, разошлите им ссылки оттуда — или направьте этот адрес на ту панель, и старые ссылки продолжат работать",
  "Managed by its own configuration — it will point itself back":
    "Управляется своей конфигурацией — она вернёт ноду обратно",
  "update panelUrl and the token file there too": "обновите там panelUrl и файл с токеном",

  "What moves to the other panel": "Что переезжает на другую панель",
  "The node keeps running throughout — it is not reinstalled, its addresses don't change, and nothing your users hold has to be re-sent.":
    "Нода всё это время работает — её не переустанавливают, адреса не меняются, и ничего из того, что уже есть у пользователей, пересылать не нужно.",
  "The node keeps running throughout — it is not reinstalled, its addresses don't change, and the configs your users hold don't have to be re-sent.":
    "Нода всё это время работает — её не переустанавливают, адреса не меняются, и конфиги, которые уже есть у пользователей, пересылать не нужно.",
  "Interfaces, with their keys and settings": "Интерфейсы, с их ключами и настройками",
  "WDTT / csqtt servers, with their configuration": "Серверы WDTT / csqtt, с их конфигурацией",
  "Users, and every device on this node": "Пользователи и все их устройства на этой ноде",
  "Stored configs — the links your users already hold keep opening them":
    "Сохранённые конфиги — ссылки, которые уже есть у пользователей, продолжат их открывать",
  "Mesh links — the other panel builds its own": "Связи меша — та панель поднимет свои",

  // The wait. It is not a progress bar: the node decides when it moves, and until it does this panel is
  // still its panel — so every line here is written to make "nothing has happened yet" reassuring.
  "Waiting for {v1} to appear on {v2}. It learns the new address on its next sync, checks that panel's identity, and only then moves — so until it does, it is still fully yours.":
    "Ждём, когда {v1} появится на {v2}. Нода узнает новый адрес на ближайшей синхронизации, проверит подлинность той панели и только потом переедет — до этого она полностью ваша.",
  "The other panel isn't answering this panel right now ({v1}). The node will keep trying; nothing is lost while it can't get through.":
    "Та панель сейчас не отвечает этой ({v1}). Нода продолжит попытки; пока связи нет, ничего не теряется.",
  "{v1} is now reporting on {v2}. This panel has discarded the token it was given, and this node's record here is yours to keep or remove.":
    "{v1} теперь отчитывается на {v2}. Эта панель удалила выданный ей токен, а запись ноды здесь можно оставить для справки или удалить.",
  "Withdrawing takes the address back. The node never left, so there is nothing to roll back — it simply stops being offered somewhere else.":
    "Отзыв забирает адрес обратно. Нода никуда не уходила, откатывать нечего — ей просто перестают предлагать переезд.",
  "Withdraw the transfer": "Отозвать передачу",
  "Transfer withdrawn — the node stays on this panel.": "Передача отозвана — нода остаётся на этой панели.",
  "Clear this": "Убрать",
  "Cleared.": "Убрано.",
  "couldn't cancel": "не удалось отменить",
  "another panel": "другая панель",
  "the other panel": "другая панель",

  // The badges. Pending borrows the superseded colour — both mean "something out there this panel no
  // longer fully owns"; done is neutral.
  "tag|transferring": "передаётся",
  "tag|transferred": "передана",
  "tag|arrived here": "пришла сюда",
  "tag|unclaimed": "нет записи",
  "Being handed to {v1}. It keeps syncing here until that panel answers it, so nothing has moved yet.":
    "Передаётся на другую панель: {v1}. Пока та панель не ответит, нода синхронизируется здесь — ничего ещё не переехало.",
  "This node now reports to {v1}. Its record here no longer controls it — keep it for reference, or remove it.":
    "Нода теперь синхронизируется с другой панелью: {v1}. Запись здесь ею больше не управляет — оставьте для справки или удалите.",

  // ── T-10, server side ───────────────────────────────────────────────────────────────────────────
  "that is a declarative (NixOS) enrolment — it writes the token to a file and carries no -key, so there is nothing here to read. On the target panel add a NEW node: its Add node screen gives a one-line command that carries both the address and the token.":
    "это декларативное (NixOS) подключение — токен пишется в файл, а -key в команде нет, так что читать здесь нечего. Добавьте на той панели НОВУЮ ноду: её экран «Добавить ноду» даёт однострочную команду с адресом и токеном.",
  "that command enrols a node on THIS panel — paste the one the OTHER panel shows under Add node":
    "эта команда подключает ноду к ЭТОЙ панели — вставьте ту, которую показывает ДРУГАЯ панель в «Добавить ноду»",
  "a transfer of this node is already in flight — cancel it first":
    "передача этой ноды уже идёт — сначала отмените её",
  "this node isn't reporting, so there is no way to tell it where to go. Bring it back first, or use Restore or migrate to rebuild it.":
    "нода не выходит на связь, поэтому сообщить ей новый адрес нечем. Сначала верните её в строй или пересоберите через «Восстановить или перенести».",
  "no transfer in flight for this node": "для этой ноды нет активной передачи",
  "no transfer to cancel": "отменять нечего",
  "the target panel presented a different certificate than the one this transfer started against":
    "та панель предъявила не тот сертификат, с которого началась эта передача",
  "that token belongs to a node that is already set up here — add a NEW node on this panel and transfer to that one":
    "этот токен принадлежит ноде, которая здесь уже настроена — добавьте на этой панели НОВУЮ ноду и передавайте на неё",
  "a different node with the same id already exists on this panel — it cannot take this one's place":
    "нода с таким id на этой панели уже есть, и занять её место нельзя",
  "the bundle names no node": "в пакете не указана нода",
  "unsupported transfer format": "неподдерживаемый формат передачи",
  "this panel can't reach {v1}: {v2}": "эта панель не может связаться с {v1}: {v2}",
  "the target panel refused the transfer: {v1}": "та панель отклонила передачу: {v1}",
  "this node's users, devices and stored configs come to {v1} MB, which is more than a panel will accept in one transfer. Move some of its devices to another node first, or transfer with config storage turned off.":
    "пользователи, устройства и сохранённые конфиги этой ноды занимают {v1} МБ — больше, чем панель примет за одну передачу. Перенесите часть её устройств на другую ноду или передавайте с выключенным хранением конфигов.",
  "this panel already holds different records under {v1}":
    "на этой панели уже есть другие записи с идентификаторами {v1}",

  // Russian leads with the predicate here — "3 обновления доступно" reads as a fragment, "Доступно 3 обновления" does not.
  "{v1} available": "Доступно {v1}",
  "Review & update": "Просмотреть и обновить",
  "Server updates": "Обновления серверов",
  "Update all": "Обновить все",
  "This device's address on the RAW datapath — it holds both at once":
    "Адрес этого устройства в RAW-датапате — оно держит оба одновременно",
  "Using the panel's fallback VK call link.": "Используется запасная VK-ссылка панели.",
  "Deployed servers on this node are behind their newest build — review and update": "Развёрнутые на этой ноде серверы отстают от новейшей сборки — просмотреть и обновить",
  "Each update swaps the server's binary and *restarts it*, which briefly drops that server's clients. This one covers {v1} on {v2} — pick a quiet moment, or update them one at a time.": "Каждое обновление подменяет бинарник сервера и *перезапускает его*, из-за чего клиенты этого сервера ненадолго отключаются. Здесь это {v1} на {v2} — выберите спокойное время или обновляйте по одному.",
  "Update {v1}": "Обновить {v1}",   // the per-fork button: {v1} is already declined ("2 ноды")
  "Update": "Обновить",
  "Everything is on its newest build.": "Все серверы на новейшей сборке.",
  "Each update swaps the server's binary and *restarts it*, which briefly drops that server's clients. This one covers {v1} across {v2} — pick a quiet moment, or update them one at a time.":
    "Каждое обновление заменяет бинарник сервера и *перезапускает его*, что ненадолго отключает клиентов этого сервера. Здесь это {v1} на {v2} — выберите тихое время или обновляйте по одному.",

  "Relay": "Релей",
  "No interface on this link can be relayed": "Ни один интерфейс на этой связи нельзя перевести в релей",
      "col|State": "Состояние",
  "relaying": "релей работает",
  "not relaying": "релей не работает",
  "Reason": "Причина",
  "waiting for the node": "ждём ноду",
  "Carried": "Передано",
  "*{v1}* can't be relayed — {v2}. It keeps forwarding.": "*{v1}* нельзя перевести в релей — {v2}. Остаётся на пересылке.",
  "CPU cap": "Лимит CPU",
  "CPU cap must be between {v1} and {v2}": "Лимит CPU должен быть от {v1} до {v2}",
    "Saving this drops every TCP connection currently crossing this link. Clients reconnect on their own.": "Сохранение оборвёт все TCP-соединения, идущие сейчас через этот тоннель. Клиенты переподключатся сами.",
  "{v1}% enforced, {v2}% set": "{v1}% применяется, задано {v2}%",
    "Forward": "Транзит",
  "Packets cross this link untouched. The simplest and cheapest option — *{node}* barely spends CPU on them and there is nothing in the path to fail. Right while the link to {peer} is healthy.": "Пакеты проходят через тоннель как есть, нода их не трогает. Самый простой и дешёвый вариант: *{node}* почти не тратит на них CPU, и ломаться по пути нечему. То, что нужно, пока связь с {peer} работает нормально.",
  "*{node}* answers the client itself and opens its own connection to {peer}. Loss on the link stops reaching the client, so a bad leg costs the user far less. In exchange it uses noticeably more CPU, and on a link that is already healthy it buys nothing. The cap is {node}'s whole relay budget, shared by every leg it accelerates.": "*{node}* сам отвечает клиенту и открывает до {peer} отдельное соединение. Потери на связи дальше клиента не идут, поэтому плохое плечо бьёт по пользователю намного слабее. Взамен заметно растёт нагрузка на CPU, а на хорошей связи выигрыша не будет. Лимит — это весь релейный бюджет {node}, общий для всех плеч, которые он ускоряет.",
      "{v1} configs are published again — saved.": "Конфиги {v1} снова публикуются — сохранено.",
  "{v1} configs hidden from the subscription — saved.": "Конфиги {v1} скрыты из подписки — сохранено.",
  "Routes": "Маршрутизирует",
  "Overlaps": "Пересечения",
  "IP ranges, networks (AS)": "Диапазоны IP, сети (AS)",
  "IP ranges, networks, sites, zones": "Диапазоны IP, сети, сайты, зоны",
  "IP ranges, networks, sites, text patterns":
    "Диапазоны IP, сети, сайты, текстовые шаблоны",
  "IP ranges, networks, sites, zones, name patterns, text patterns": "Диапазоны IP, сети, сайты, зоны, шаблоны имён, текстовые шаблоны",
  "First match — the order you set": "Первое совпадение — в заданном вами порядке",
  "Most specific name; IP rules in order": "Самое точное имя; правила по IP — по порядку",
  "The node becomes your clients' resolver: it answers their plain DNS and routes by the hostnames it sees, per-service precise. Trade-off: it sees and downgrades the client's DNS. A client that uses its own encrypted DNS (DoH or DoT) goes unseen — its hostname rules don't match, though rules by IP still route — so the panel marks that device instead of cutting its DNS off. To stop encrypted DNS, turn on the interface's DoH / DoT / DoQ block: it drops known DoH providers and all DoT, a DoH server it doesn't recognise can still slip past, and a client whose only resolver is encrypted stops resolving. A client answering from its own cache never asks, so a rule you add after it looked a name up takes effect on its next lookup — the node caps what clients may keep at 60 seconds for exactly that reason.":
    "Нода становится резолвером клиентов: отвечает на их обычный DNS и маршрутизирует по именам хостов, которые видит, точно до сервиса. Плата: она видит и понижает DNS клиента. Клиент со своим шифрованным DNS (DoH или DoT) остаётся ей невидим — его правила по имени хоста не срабатывают, хотя правила по IP работают, — поэтому панель помечает такое устройство, а не отрезает ему DNS. Чтобы остановить шифрованный DNS, включите на интерфейсе блокировку DoH / DoT / DoQ: она режет DoH известных провайдеров и весь DoT, незнакомый ей DoH-сервер всё же проскочит, а клиент, у которого есть только шифрованный резолвер, перестанет разрешать имена. Клиент, отвечающий из собственного кэша, вообще не спрашивает, поэтому правило, добавленное после того как он разрешил имя, сработает лишь на следующем запросе — именно поэтому нода ограничивает срок хранения ответа у клиента 60 секундами.",
  "Scans the SNI from each TLS handshake entirely in the kernel (xt_string) — no userspace helper, and your clients' DNS (DoH, DoT or plain) is never touched. Runs in parallel across CPUs, so it stays light even at high connection rates. Needs the node's kernel to provide xt_string + ipset. A site rule matches the name and its subdomains; it can also catch a longer name that carries the site inside it (example.com.evil.net), and name endings like *.ru cannot be matched here at all — this node counts them and says so, so you can move them to Force-DNS or Hybrid SNI. The first connection to a new site is reset while its address is learned; the client reconnects at once and every later connection follows the rule. A Block by name refuses every connection to that name and never blocks another site on the same address; domain block lists are too long for an in-kernel scan, so they run on Force-DNS or Hybrid SNI. QUIC / HTTP3 is dropped, so browsers use TLS over TCP, which is read; names hidden by ECH fall back to IP rules.":
    "Читает SNI из каждого TLS-рукопожатия целиком в ядре (xt_string) — без помощника в userspace, и DNS клиентов (DoH, DoT или обычный) не трогается вовсе. Работает параллельно по ядрам, поэтому остаётся лёгким даже при большом числе соединений. Требует xt_string и ipset в ядре ноды. Правило для сайта совпадает с самим именем и его поддоменами; оно может поймать и более длинное имя, внутри которого есть этот сайт (example.com.evil.net), а окончания имён вроде *.ru здесь не сопоставляются вовсе — нода их считает и сообщает об этом, чтобы вы перевели их на Force-DNS или Hybrid SNI. Первое соединение с новым сайтом сбрасывается, пока узнаётся его адрес; клиент сразу переподключается, и все следующие соединения идут по правилу. Блокировка по имени отказывает каждому соединению с этим именем и никогда не блокирует другой сайт на том же адресе; доменные списки блокировки слишком длинные для чтения в ядре, поэтому они работают на Force-DNS или Hybrid SNI. QUIC / HTTP3 отбрасывается, поэтому браузеры переходят на TLS поверх TCP, который читается; имена, скрытые ECH, маршрутизируются по правилам для IP.",
  "Open {v1} and its routing rules": "Открыть {v1} и её правила маршрутизации",
  "Held on this node, but no rule on it names this list.": "Держится на этой ноде, но ни одно её правило этот список не называет.",
  "not used here": "здесь не используется",
  "held on this node, and the interfaces that ask for them": "держатся на этой ноде — и интерфейсы, которые их просят",
  "A leftover pin — no rule names this list. Clear it from every node.": "Остался закреплённым — ни одно правило его не называет. Убрать со всех нод.",
  "Nothing held here yet. Lists arrive on their own when an interface's routing rule names one — add them in *Interfaces*, on the interface that needs them.": "Пока ничего не держится. Списки появляются сами, когда правило интерфейса называет один из них — добавляйте их в *Интерфейсах*, на том интерфейсе, которому они нужны.",
  "one set of addresses, reused by rules on any node — edited in one place":
    "один набор адресов, используемый правилами на любой ноде — правится в одном месте",
  "No lists yet. Worth making when the same addresses are wanted by more than one rule — otherwise type them straight into the rule.":
    "Списков пока нет. Стоит завести, когда одни и те же адреса нужны нескольким правилам — иначе впишите их прямо в правило.",
  "Edit this list": "Изменить список",
  // §5.4: a list whose every token was unreadable is not shortened, it is GONE — its own sentence
  "the list {v1} had nothing readable in it — not saved": "в списке {v1} не оказалось ничего читаемого — не сохранён",
  "the list id {v1} already means something to a rule — the list was saved under a new id": "идентификатор списка {v1} уже что-то значит для правила — список сохранён под новым идентификатором",
  "Show as text — copy it out, paste it in, or edit every target at once": "Показать текстом — скопировать, вставить или отредактировать все адреса сразу",
  // the labelled foot toggle (custom-list sheet) — a pair, so the label always says where you are going
  "Show text": "Текстом",
  "Show badges": "Значками",
  "Targets, one per line": "Адреса, по одному в строке",
  "One target per line — example.com, *.ru, 10.0.0.0/8, AS13335": "По одному адресу в строке — example.com, *.ru, 10.0.0.0/8, AS13335",
  "{v1} in this rule": "{v1} в этом правиле",
  "Rule emptied.": "Правило очищено.",
  "Text discarded — the rule is unchanged.": "Текст отброшен — правило не изменилось.",
  "Back to badges — reads every line and turns it into a target. Escape discards instead.": "Обратно в плашки — каждая строка станет адресом. Escape — отбросить.",
  "For all traffic, use “Everything else” below the rules": "Для всего трафика используйте «Всё остальное» под правилами",
  "No list called {v1} on this panel": "На этой панели нет списка {v1}",
  "Add this list to the rule": "Добавить этот список в правило",
  "{v1} list — the panel resolves it and every node routing it pulls the same copy.": "Список {v1} — панель его разворачивает, и каждая нода, которая его маршрутизирует, тянет одну и ту же копию.",
  "Unknown list": "Неизвестный список",
  "No list with this id — its provider may be switched off in Settings, or the list was withdrawn upstream. The rule keeps it, and it matches nothing until it comes back.": "Списка с таким id нет — возможно, его источник выключен в настройках или список убрали на стороне провайдера. Правило его сохраняет, но совпадать он не будет, пока не вернётся.",
  // A LIST badge: «список … не найден» — masculine, unlike the bare "not found" ("не найдено") used
  // for an ASN lookup, which is why this one is namespaced rather than sharing that key.
  "list|not found": "не найден",
  "list|empty": "пусто",
  "The panel resolved this list and it holds nothing — check the id, or the source may have emptied it.": "Панель развернула этот список, и в нём ничего нет — проверьте id или источник мог его опустошить.",
  "Edit discarded — {v1} is unchanged": "Правка отменена — {v1} без изменений",
  // ── server sentences that reached the browser in English (G7) ──
  "%s: %s needs a domain URL, not an IP address.": "%s: для %s нужен URL с доменом, а не IP-адрес.",
  "%s: port %d can't be reached behind Cloudflare — a cf15 origin cert is only valid there. Use one of: %s.": "%s: порт %d недоступен через прокси Cloudflare — сертификат cf15 действует только там. Используйте один из: %s.",
  "%s: port must be a number between 1 and 65535.": "%s: порт должен быть числом от 1 до 65535.",
  "%s: the listen IP %s is an IPv6 address, and this server listens on IPv4 only. Use 0.0.0.0 (every IPv4 address), 127.0.0.1 or one of this box's IPv4 addresses.":
    "%s: адрес прослушивания %s — это IPv6, а этот сервер слушает только IPv4. Укажите 0.0.0.0 (все адреса IPv4), 127.0.0.1 или один из IPv4-адресов этой машины.",
  "Added a pool VK link": "Выдана ссылка VK из пула",   // before card calls (1.8.13); old log rows keep it
  "Gave a call link from the pool": "Выдана ссылка на звонок из пула",
  "Created a call link": "Создана ссылка на звонок",
  "Captured node fingerprint": "Снят отпечаток ноды",
  "Changed deployment settings": "Изменены настройки подключения",
  "Changed deployment speed limit": "Изменено ограничение скорости подключения",
  "Changed device speed limit": "Изменено ограничение скорости устройства",
  "Changed group speed limit": "Изменено ограничение скорости группы",
  "Cloudflare Origin (cf15) TLS needs a Cloudflare Origin CA token (Zone:SSL + Certificates:Edit) — add it before switching.": "Для TLS Cloudflare Origin (cf15) нужен токен Origin CA (Zone:SSL + Certificates:Edit) — добавьте его до переключения.",
  "Cloudflare TLS needs a Cloudflare DNS API token (Zone:DNS:Edit + Zone:Read) — add it before switching, otherwise it issues a self-signed certificate Cloudflare rejects (526).": "Для TLS Cloudflare нужен токен DNS API (Zone:DNS:Edit + Zone:Read) — добавьте его до переключения, иначе будет выпущен самоподписанный сертификат, который Cloudflare отклонит (526).",
  "Debug": "Отладка",
  "Disable DTLS": "Отключить DTLS",
  "Dismissed the transfer note": "Скрыто уведомление о переносе",
  "Imported user from a server the node runs": "Импортирован пользователь с сервера, который держит нода",
  "Interface came back different from the request": "Интерфейс вернулся не таким, каким его запросили",
  "Manual Captcha": "Ручная капча",
  "Panel and subscription are on the same host and port but different paths — two separate servers can't share host:port. Use a different subdomain or a different port.": "Панель и подписка на одном хосте и порту, но с разными путями — два отдельных сервера не могут делить host:port. Возьмите другой поддомен или другой порт.",
  "Panel and subscription can't share the same address and port (%s:%d).": "Панель и подписка не могут делить один адрес и порт (%s:%d).",
  "Subscription: the panel is moving to a domain, so the subscription address must be a domain too — a Let's Encrypt certificate for a name cannot cover an IP address.": "Подписки: панель переходит на домен, поэтому адрес подписок тоже должен быть доменом — сертификат Let's Encrypt на имя не покрывает IP-адрес.",
  "Panel: with direct TLS (mode “%s”) the panel is reached directly, so it can't listen on %s (loopback) — it wouldn't be reachable from outside (Cloudflare/clients get 521). Use 0.0.0.0 or a public IP. Loopback is only valid behind a reverse proxy (TLS mode “None”).": "Панель: при прямом TLS (режим «%s») к панели обращаются напрямую, поэтому она не может слушать %s (loopback) — снаружи её будет не достать (Cloudflare и клиенты получат 521). Возьмите 0.0.0.0 или публичный IP. Loopback имеет смысл только за обратным прокси (режим TLS «Нет»).",
  "Received transferred node": "Принята перенесённая нода",
  "Reinstalling csqtt": "Переустановка csqtt",
  "Restoring an exit key from the vault": "Восстановление ключа выхода из хранилища",
  "Kept the exit's new key and forgot the previous one": "Оставлен новый ключ выхода, прежний забыт",
  "Rolling back csqtt": "Откат csqtt",
  "Starting interface": "Запуск интерфейса",
  "Reset routing": "Маршрутизация сброшена",
  "Transfer cleared": "Отметка о переносе снята",
  "act|Reset learned IPs": "Выученные IP сброшены",
  // a device's stored activity verbs and details, as js/i18n.js shows them (item 25). The stored English keys keep their entries
  // (activity_log_keys_selftest), in the same words, though the screen reads these.
  "act|Created device": "Устройство создано",
  "act|Created WDTT device": "Создано устройство WDTT",
  "act|Created csqtt device": "Создано устройство csqtt",
  "act|Deleted device": "Устройство удалено",
  "act|Renamed device": "Устройство переименовано",
  "act|Edited device config": "Конфиг устройства изменён",
  "act|Assigned device": "Устройство назначено",
  "act|Unassigned device": "Устройство отвязано",
  "act|Adopted device": "Устройство принято",
  "act|Corrected device address": "Адрес устройства исправлен",
  "act|Rotated csqtt device password": "Пароль устройства csqtt заменён",
  "act|Imported device from an adopted container": "Устройство импортировано из перенятого контейнера",
  "act|Imported device from an onboarded interface": "Устройство импортировано с принятого интерфейса",
  "act|Added connection": "Добавлено подключение",
  "act|Removed connection": "Подключение убрано",
  "act|Changed connection settings": "Изменены настройки подключения",
  "act|Changed connection speed limit": "Изменено ограничение скорости подключения",
  "devices kept on {v1}; copies removed: {v2}": "устройства остались на {v1}; копии удалены: {v2}",
  "couldn't read {v1} — adopted from the live interface instead (keys, devices and ports kept; any DNS/Table/PostUp lines in that file are not)":
    "не удалось прочитать {v1} — взят работающий интерфейс (ключи, устройства и порты сохранены; строки DNS/Table/PostUp из того файла — нет)",
  "with the panel": "вместе с панелью",
  "was {v1}": "был у {v1}",
  "fresh key issued": "выдан новый ключ",
  "VK pool changed": "Пул VK изменён",   // before card calls (1.8.13); old log rows keep it
  "Call link pool changed": "Пул ссылок на звонки изменён",
  "reassigned {count}": "переназначено: {count}",
  "Changed VK links per new user": "Изменено число VK-ссылок для нового пользователя",   // before card calls (1.8.13); old log rows keep it
  "Changed call links of each kind per new user": "Изменено число ссылок каждого вида для нового пользователя",
  "Reclaimed a WDTT server": "Возвращён сервер WDTT",
  "Reclaimed a csqtt server": "Возвращён сервер csqtt",
  "{count} kept": "сохранено: {count}",
  "no users in its store": "в его хранилище нет устройств",
  "no devices in its store": "в его хранилище нет устройств",
  "the node never reported the restored key — it may be too old to accept one": "нода так и не сообщила о восстановленном ключе — возможно, она слишком старая, чтобы его принять",
  "automatic, attempt {v1} of {v2}": "автоматически, попытка {v1} из {v2}",
  "act|AmneziaWG parameters": "параметры AmneziaWG",
  "act|listen port": "порт прослушивания",
  "Load the AmneziaWG module": "Запрошена загрузка модуля AmneziaWG",
  "couldn't read {v1} — adopted from the live interface instead (keys, peers and ports kept; any DNS/Table/PostUp lines in that file are not)":
    "не удалось прочитать {v1} — взят работающий интерфейс (ключи, устройства и порты сохранены; строки DNS/Table/PostUp из того файла — нет)",
  "The local-node port %d clashes with the panel/subscription port — pick a distinct, free loopback port for the co-located node.": "Порт локальной ноды %d конфликтует с портом панели или подписки — выберите для неё отдельный свободный loopback-порт.",
  "Transfer cancelled": "Перенос отменён",
  "Transfer started": "Перенос начат",
  "Transferred": "Перенесено",
  "Updating csqtt to latest": "Обновление csqtt до последней версии",
  // MRTT from upstream (1.8.12 item 33): one version for every MRTT server on the panel
  "Updating MRTT": "Обновление MRTT",
  "MRTT update failed": "Обновить MRTT не удалось",
  "Update moves every MRTT server on this panel to {v1}; a node held on a version stays on it.": "Обновление переводит все серверы MRTT этой панели на {v1}; нода, закреплённая на версии, остаётся на ней.",
  "The panel already has MRTT {v1}; there is nothing newer. Every other MRTT server moves to it at its node's next sync — except on a node held on another version, offline, or unable to download MRTT.": "На панели уже MRTT {v1}, новее нет. Остальные серверы MRTT перейдут на неё при следующей синхронизации своей ноды — кроме ноды, закреплённой на другой версии, недоступной или не сумевшей скачать MRTT.",
  "The server runs {v1} until the node moves it.": "Сервер работает на {v1}, пока нода его не переведёт.",
  // a server's or a proxy's program on its way to the node (1.8.14 card 17)
  "tag|downloading": "скачивается",
  "tag|download failed": "не скачалось",
  "The node is downloading the new version. Until then the server runs the old one and clients stay connected.": "Нода скачивает новую версию. До тех пор сервер работает на прежней, клиенты остаются на связи.",
  "The node is downloading this server. It starts by itself when the download is done.": "Нода скачивает этот сервер. Он запустится сам, когда скачивание закончится.",
  "The node is downloading this proxy. It starts by itself when the download is done.": "Нода скачивает этот прокси. Он запустится сам, когда скачивание закончится.",
  "The node could not download the new version: *{err}*. It tries again every 5 minutes.": "Нода не смогла скачать новую версию: *{err}*. Она пробует снова каждые 5 минут.",
  "The node could not download this server: *{err}*. It tries again every 5 minutes.": "Нода не смогла скачать этот сервер: *{err}*. Она пробует снова каждые 5 минут.",
  "The node tries again every 5 minutes": "Нода пробует снова каждые 5 минут",
  "The author of MRTT removed this version, so it can't be downloaded. Update MRTT in Settings → Turn proxies: press “Check for updates” at the bottom, then “update to …” in the ttrroyy row at the top. If this node is held on a version, pick another one with that row's gear.": "Автор MRTT удалил эту версию, поэтому скачать её нельзя. Обновите MRTT в «Настройки → Turn-прокси»: нажмите «Проверить обновления» внизу, затем «обновить до …» в строке ttrroyy вверху. Если эта нода закреплена на версии, выберите другую шестерёнкой в той же строке.",
  "The node could not start this server: *{err}*": "Нода не смогла запустить этот сервер: *{err}*",
  "{v1} did not stay up on the node — it is back on {v2}: {v3}": "{v1} не удержалась на ноде — нода вернулась на {v2}: {v3}",
  "GitHub did not answer, so the newest MRTT is not known — nothing changed": "GitHub не ответил, поэтому новейшая версия MRTT неизвестна — ничего не изменилось",
  "Downloading MRTT {v1} — the servers follow when it is in": "Загружаем MRTT {v1} — серверы перейдут на неё, когда загрузка закончится",
  "MRTT {v1} was not taken: {v2}": "MRTT {v1} не принята: {v2}",
  "An MRTT version older than 2.1 turns away each device that first connected on 2.1 or newer (it counts as a second device on the password); they connect again once the server is back on 2.1 or newer.": "Версия MRTT ниже 2.1 не пускает устройство, впервые подключившееся на 2.1 или новее (оно считается вторым устройством на пароле); такие устройства подключатся снова, когда сервер вернётся на 2.1 или новее.",
  "VK bypass": "Обход VK",
  "VK pool changed — reassigned %d user(s)": "Пул VK изменён — переназначено пользователей: %d",
  "VK links per new user: %d → %d": "VK-ссылок новому пользователю: %d → %d",
  "Verified the escrowed key opens": "Проверено, что депонированный ключ открывается",
  "bad device name": "неверное имя устройства",
  "bad host": "неверный хост",
  "exit device refused: ": "устройство выхода отклонено: ",
  "family must be iface or wdtt": "family должен быть iface или wdtt",
  "family must be wdtt or csqtt": "family должен быть wdtt или csqtt",
  "keepalive must be 0-65535": "keepalive должен быть от 0 до 65535",
  "keepalive must be a number": "keepalive должен быть числом",
  "key escrow is not enabled on this panel": "депонирование ключей на этой панели не включено",
  "mtu must be 576-9200": "mtu должен быть от 576 до 9200",
  "no escrowed key for {v1} to verify": "для {v1} нет депонированного ключа, который можно проверить",
  "not JSON": "не JSON",
  "not a sealed key": "не запечатанный ключ",
  "paste the target panel's transfer token (or its enrolment command)": "вставьте токен переноса целевой панели (или её команду подключения)",
  "pool must be a list": "пул должен быть списком",
  "relay_mode must be {v1} or {v2}": "relay_mode должен быть {v1} или {v2}",
  "relay_quota_pct must be a whole number of percent": "relay_quota_pct должен быть целым числом процентов",
  "relay_quota_pct must be between {v1} and {v2}": "relay_quota_pct должен быть от {v1} до {v2}",
  "role must be primary, backup, or empty": "role должен быть primary, backup или пустым",
  "subnet must be an IPv4 CIDR (e.g. 10.66.70.1/24)": "подсеть должна быть IPv4 CIDR (например, 10.66.70.1/24)",
  "that enrolment command carries no -key and -host pair — copy the whole line. Simpler: paste the other panel's Transfer token instead.": "в этой команде подключения нет пары -key и -host — скопируйте строку целиком. Проще: вставьте токен переноса с другой панели.",
  "that is neither a transfer token nor an enrolment command. On the other panel: Nodes -> Add node, and copy the Transfer token it shows.": "это не токен переноса и не команда подключения. На другой панели: Ноды → Добавить ноду, и скопируйте показанный токен переноса.",
  "that looks like a transfer token but this panel cannot read it — copy it again from the other panel's Add node screen, whole and unaltered.": "похоже на токен переноса, но эта панель не может его прочитать — скопируйте его заново с экрана «Добавить ноду» другой панели, целиком и без изменений.",
  "that transfer token carries no usable node key — copy it again": "в этом токене переноса нет пригодного ключа ноды — скопируйте его заново",
  "that transfer token carries no usable panel address: %r": "в этом токене переноса нет пригодного адреса панели: %r",
  "that transfer token is damaged — copy it again from the other panel": "этот токен переноса повреждён — скопируйте его заново с другой панели",
  "that version isn't a published csqtt build": "это не опубликованная сборка csqtt",
  "the -host in that command isn't a usable address: %r": "-host в этой команде не является пригодным адресом: %r",
  "the node reports no usable subnet for {v1}": "нода не сообщает пригодной подсети для {v1}",
  "the target panel didn't recognise that token — it may have been rotated, or it may belong to a different panel than the address it carries": "целевая панель не признала этот токен — возможно, он был перевыпущен или принадлежит не той панели, чей адрес несёт",
  "there is no mesh to re-provision — this fleet has one node": "перевыпускать нечего — во флоте одна нода",
  "there is no superseded box to roll back to": "нет заменённого сервера, к которому можно откатиться",
  "this node already manages {v1}": "эта нода уже управляет {v1}",
  "this node doesn't report a {v1} server on {v2} — refresh and try again": "эта нода не сообщает о сервере {v1} на {v2} — обновите и попробуйте снова",
  "unknown congestion control {v1}": "неизвестный контроль перегрузки {v1}",
  "unknown csqtt instance": "неизвестный экземпляр csqtt",
  "unknown interface": "неизвестный интерфейс",
  "unknown mode": "неизвестный режим",
  "unknown operation": "неизвестная операция",
  "{v1} isn't a usable host or address": "{v1} не является пригодным хостом или адресом",

  // ── the VK TURN Proxy import hint: four finished sentences, one per (launcher × vk-missing) ──
  "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app — it runs as a launcher for that core, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside once you add a VK link.": "Импортируйте ядро {v1} (client-android-arm64 из релизов {v1}) в приложение VK TURN Proxy — оно работает как лаунчер для этого ядра, затем отсканируйте QR (Профили → Импорт) или вставьте текст VKTGZ: — ссылка на звонок VK и эндпоинт едут внутри, как только вы добавите ссылку VK.",
  "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app — it runs as a launcher for that core, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside.": "Импортируйте ядро {v1} (client-android-arm64 из релизов {v1}) в приложение VK TURN Proxy — оно работает как лаунчер для этого ядра, затем отсканируйте QR (Профили → Импорт) или вставьте текст VKTGZ: — ссылка на звонок VK и эндпоинт едут внутри.",
  "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside once you add a VK link.": "Импортируйте ядро {v1} (client-android-arm64 из релизов {v1}) в приложение VK TURN Proxy, затем отсканируйте QR (Профили → Импорт) или вставьте текст VKTGZ: — ссылка на звонок VK и эндпоинт едут внутри, как только вы добавите ссылку VK.",
  "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside.": "Импортируйте ядро {v1} (client-android-arm64 из релизов {v1}) в приложение VK TURN Proxy, затем отсканируйте QR (Профили → Импорт) или вставьте текст VKTGZ: — ссылка на звонок VK и эндпоинт едут внутри.",

  // ── an exit whose tunnel is up but whose server never answered ──
  "The tunnel is up, but its server has never answered. Check the endpoint and the keys — and if the server is AmneziaWG, its profile must be pasted with its obfuscation lines intact.":
    "Туннель поднят, но его сервер ни разу не ответил. Проверьте эндпоинт и ключи — а если сервер AmneziaWG, его профиль нужно вставлять вместе со строками обфускации.",
  "The tunnel is up, but its server has never answered. Check the endpoint, the keys, and that the server really is AmneziaWG with these exact obfuscation values.":
    "Туннель поднят, но его сервер ни разу не ответил. Проверьте эндпоинт, ключи и то, что сервер действительно AmneziaWG именно с этими параметрами обфускации.",
  "Latency": "Задержка",
  "{v1} ms": "{v1} мс",
  "Show the reason": "Показать причину",
  "This exit isn't working": "Этот выход не работает",
  "The node reports: {v1}": "Нода сообщает: {v1}",
  // Sentences swg-noded puts in an exit's `error`, shown verbatim by exitHealth. Sentence-as-key, like the
  // panel's own server messages — T() returns any it does not know unchanged.
  "the escrowed key did not open — it may be sealed to a different vault": "запечатанный ключ не открылся — возможно, он запечатан под другое хранилище",
  "tls fingerprint mismatch": "отпечаток TLS не совпадает",
  "unusable device name": "недопустимое имя устройства",
  "binary download failed": "не удалось скачать бинарник",
  "agent non-JSON": "агент ответил не JSON",
  "The escrowed key could not be put back — the node has kept the one it has.": "Ключ из хранилища вернуть не удалось — нода оставила тот, что у неё есть.",
  "It reports: {v1}": "Она сообщает: {v1}",
  "Try again from a browser that can open the vault; if this node was rebuilt since the key was sealed, the escrow has to be re-sealed to it.": "Повторите из браузера, который может открыть хранилище; если ноду пересобирали после запечатывания ключа, хранилище нужно перезапечатать под неё.",
  "No ping reply from the exit's server — it may not answer ping — so its latency can't be measured. A request through the tunnel to a public site takes {v1} ms, which also includes however far that site is.":
    "Сервер выхода не ответил на ping — возможно, он на него не отвечает, — поэтому задержку измерить нельзя. Запрос через туннель к публичному сайту занимает {v1} мс — но туда входит и то, насколько далёк сам сайт.",
  "No ping reply from the exit's server — it may not answer ping — so its latency can't be measured.":
    "Сервер выхода не ответил на ping — возможно, он на него не отвечает, — поэтому задержку измерить нельзя.",
  "Round trip from this node to the exit's own server.": "Круговая задержка от этой ноды до собственного сервера выхода.",
  "Round trip from this node to the exit's own server. A request through the tunnel to a public site takes {v1} ms, which also includes however far that site is.": "Круговая задержка от этой ноды до собственного сервера выхода. Запрос через туннель к публичному сайту занимает {v1} мс — но туда входит и то, насколько далёк сам сайт.",
  // ── AmneziaWG 3.1 (docs/AWG3-PLAN.md §7.7): the version switch, its window, the 3.1 badges' tooltip, the Settings preset ──
  "AmneziaWG 3.1": "AmneziaWG 3.1",
  "val|set": "задан",
  "val|new on switch": "новый при переключении",
  "Only apps that carry AmneziaWG 3.1 can connect: Amnezia VPN 5.0.1.5 or newer, AmneziaWG from the App Store or from GitHub (not the Google Play build), WG Tunnel 5.6 or newer. WINGS V, Keenetic and MikroTik cannot.": "Подключатся только приложения с поддержкой AmneziaWG 3.1: Amnezia VPN 5.0.1.5 и новее, AmneziaWG из App Store или с GitHub (не сборка из Google Play), WG Tunnel 5.6 и новее. WINGS V, Keenetic и MikroTik — нет.",
  "AmneziaWG version": "Версия AmneziaWG",
  "Every AmneziaWG app can connect.": "Подходит любое приложение AmneziaWG.",
  "Devices on {v1}": "Устройства на {v1}",
  "Filter by device, user or address…": "Устройство, пользователь или адрес…",
  "tag|gateway": "шлюз",
  "No device matches “{q}”.": "Нет устройств под «{q}».",
  "No device is on this interface.": "На этом интерфейсе нет устройств.",
  "Switch {v1} to AmneziaWG 3.1": "Перевести {v1} на AmneziaWG 3.1",
  "Switch {v1} back to AmneziaWG 2.0": "Вернуть {v1} на AmneziaWG 2.0",
  "A turn proxy whose app carries AmneziaWG 2.0 only points here": "Сюда указывает turn-прокси, приложение которого понимает только AmneziaWG 2.0",
  "Switch to 3.1": "Перевести на 3.1",
  "Switch back to 2.0": "Вернуть на 2.0",
  "Network gateways on {v1} — the networks behind each one go dark until it imports the new config:": "Шлюзы сетей на {v1} — сети за каждым из них пропадут, пока он не импортирует новый конфиг:",
  "The panel refuses this switch while these turn proxies point at {v1} — their app carries AmneziaWG 2.0 only:": "Панель откажет в переключении, пока эти turn-прокси указывают на {v1} — их приложение понимает только AmneziaWG 2.0:",
  "Point each at a 2.0 interface, or delete it, and switch once the node has applied that.": "Направьте каждый на интерфейс 2.0 или удалите его и переключайте, когда нода это применит.",
  "Every device on {v1} needs the new config and cannot connect until it imports it.": "Каждому устройству на {v1} нужен новый конфиг — до его импорта оно не подключится.",
  "Affected: {v1} of {v2}.": "Затронуто: {v1} у {v2}.",
  "Affected: {v1}.": "Затронуто: {v1}.",
  "No device is on this interface yet — nothing to re-import.": "На этом интерфейсе пока нет устройств — импортировать заново нечего.",
  "Turn proxies forwarding here: {v1} — their links carry the new config, and their users re-import it too.": "Turn-прокси, ведущие сюда: {v1} — их ссылки несут новый конфиг, и их пользователям тоже нужно импортировать его заново.",
  "Subscription pages and the panel's QR codes show the new config at once; each device still has to import it.": "Страницы подписки и QR-коды панели сразу показывают новый конфиг; импортировать его каждому устройству всё равно нужно.",
  "One of S1–S4 is below 12, which header protection refuses — the switch draws new ones.": "Одно из значений S1–S4 меньше 12, а защита заголовков такого не принимает — переключение задаст новые.",
  "{v1} is not reporting — the switch applies when it is back. Until then its clients keep working on the old config, and new QR codes already show the new one.": "{v1} не выходит на связь — переключение применится, когда она вернётся. До тех пор её клиенты работают на старом конфиге, а новые QR-коды уже показывают новый.",
  "AmneziaWG version for new interfaces": "Версия AmneziaWG для новых интерфейсов",
  "Where the create form's switch starts. A node that cannot run 3.1 starts on 2.0, and existing interfaces keep their version.": "С какой версии начинает переключатель в форме создания. На ноде, которая не умеет 3.1, он начинает с 2.0, а существующие интерфейсы сохраняют свою версию.",
  // …and the panel's own sentences for it (P1 + P2: the refusals and the checks a 3.1 save makes). Counts never lead a verb.
  "HeaderProtectionKey must be a 32-byte key in base64, not all zeros": "HeaderProtectionKey должен быть 32-байтовым ключом в base64, не из одних нулей",
  "RekeyAfterTime + RekeyTimeout + KeepaliveTimeout (up to {v1} s) must not exceed RejectAfterTime ({v2} s at least) — the node would drop data a client still sends": "RekeyAfterTime + RekeyTimeout + KeepaliveTimeout (до {v1} с) не должны превышать RejectAfterTime (не меньше {v2} с) — иначе нода будет отбрасывать данные, которые клиент ещё отправляет",
  "awg_gen must be \"2.0\" or \"3.1\"": "awg_gen должен быть \"2.0\" или \"3.1\"",
  "{v1} cannot run AmneziaWG 3.1 while a turn proxy whose app carries AmneziaWG 2.0 only points at its port: {v2}. Point it at a 2.0 interface, or delete it, and try again once the node has applied that": "{v1} не может работать на AmneziaWG 3.1, пока на его порт указывает turn-прокси, приложение которого понимает только AmneziaWG 2.0: {v2}. Направьте его на интерфейс 2.0 или удалите и повторите, когда нода это применит",
  "{v1} is a mesh link — its type comes from the mesh settings (Settings → Mesh), and a re-provision rebuilds it": "{v1} — меш-линк: его тип задаётся в настройках меша (Настройки → Меш), а пересоздание перестраивает линк",
  // the mesh link type (docs/AWG-OMIT-AND-MESH-GEN-PLAN.md Part B)
  "Mesh link type": "Тип меш-линков",
  "A pair where either node cannot run AmneziaWG 3.1 is linked at 2.0, and its node says why.": "Пара, где хотя бы одна нода не умеет AmneziaWG 3.1, связывается на 2.0, и нода объясняет почему.",
  "No obfuscation — DPI can block it across borders.": "Без обфускации — на межгосударственных каналах DPI может её заблокировать.",
  "Mesh link type → {v1}, for new links": "Тип меш-линков → {v1}, для новых линков",
  "Default mesh link type": "Тип меш-линков по умолчанию",
  "Link type": "Тип линка",
  "set on this link": "задан для линка",
  "AWG params set on this link": "параметры AWG заданы для линка",
  "type and AWG params set on this link": "тип и параметры AWG заданы для линка",
  "Saving rebuilds this link on both ends — it drops for a few seconds while they reconnect.": "Сохранение пересоберёт этот линк на обоих концах — он пропадёт на несколько секунд, пока они переподключаются.",
  "This link only, both ends. Default follows the fleet's type in Settings → Mesh.": "Только этот линк, на обоих концах. «По умолчанию» берёт тип флота из «Настройки → Меш».",
  "What new links are made as. One link can have a type and AWG params of its own — on its card under Node connections, on a node's page. Re-provision a node to move its existing links to this default.":
    "Каким создаются новые линки. У отдельного линка могут быть свои тип и параметры AWG — на его карточке в «Связях ноды» на странице ноды. Чтобы перевести существующие линки ноды на этот тип, пересоздайте их.",
  "Default mesh AWG params": "Параметры AWG меша по умолчанию",
  "The AmneziaWG 3.1 values set here are kept for AWG 3.1 links — select AWG 3.1 to see them.": "Заданные здесь значения AmneziaWG 3.1 сохраняются для линков AWG 3.1 — выберите AWG 3.1, чтобы их увидеть.",
  "S and H are drawn fresh; the 3.1 fields take what they inherit (the values shown in them), whose ranges the protocol randomises on its own.": "S и H выбираются заново; поля 3.1 получают то, что наследуют (значения, показанные в них), — их диапазоны протокол и так перебирает случайно.",
  "Obfuscation for new AmneziaWG mesh links, unless a link sets its own on its card. Blank = auto (a fresh set per link).":
    "Маскировка для новых меш-линков AmneziaWG, если линк не задаёт свою на своей карточке. Пусто — авто (свой набор на каждый линк).",
  "val|per link": "свой у каждого",
  "Each link gets a key of its own.": "Каждый линк получает собственный ключ.",
  "On for every AmneziaWG 3.1 link.": "Включено для каждого линка AmneziaWG 3.1.",
  "What AmneziaWG 3.1 links add to the fields above. A blank cell takes the value shown in it — the mesh default, or the 3.1 defaults in Settings → Interfaces; - for no such line.": "Что линки AmneziaWG 3.1 добавляют к полям выше. Пустая ячейка берёт значение, показанное в ней, — значение меша по умолчанию или значения 3.1 по умолчанию из «Настройки → Интерфейсы»; - — такой строки не будет.",
  "No nodes yet — enroll a node to link it to the others.": "Нод пока нет — подключите ноду, чтобы связать её с остальными.",
  "Link to {v1} ({v2}) is {v3}: {v4}": "Линк к {v1} ({v2}) — {v3}: {v4}",
  "the mesh MTU ({v1}) is too high for AmneziaWG 3.1 — header protection needs a link MTU of 1428 or less": "MTU меша ({v1}) слишком велик для AmneziaWG 3.1 — защите заголовков нужен MTU линка не больше 1428",
  // a link that kept what it was made with, and how to rebuild that one link (q189 PR-4) — never "re-provision the node": that rebuilds all its links
  "made from part of a template — {v1} missing, so this link may not handshake, or runs without those lines (plain WireGuard on the wire); {v2}": "собран из части шаблона — нет {v1}, поэтому линк может не устанавливать соединение или работать без этих строк (по сети идёт обычный WireGuard); {v2}",
  "it should be {v1}, but a link keeps the type it was made with until it is rebuilt — {v2}": "должен быть {v1}, но линк остаётся того типа, с которым создан, пока его не пересоберут — {v2}",
  "to rebuild this link alone, pick {v1} as its type on its card under Node connections and Save": "чтобы пересобрать только этот линк, выберите тип {v1} на его карточке в «Связях ноды» и сохраните",
  "to rebuild this link alone, pick Default as its type on its card under Node connections and Save": "чтобы пересобрать только этот линк, выберите тип «По умолчанию» на его карточке в «Связях ноды» и сохраните",
  "to rebuild this link alone, pick Default as its type on its card under Node connections and Save, then {v1} and Save again": "чтобы пересобрать только этот линк, выберите тип «По умолчанию» на его карточке в «Связях ноды» и сохраните, затем выберите {v1} и сохраните ещё раз",
  // an AmneziaWG field set to none ("-") — docs/AWG-OMIT-AND-MESH-GEN-PLAN.md Part A
  "{v1} cannot hold an empty AmneziaWG field yet — it is offline or needs an update": "{v1} пока не может хранить пустое поле AmneziaWG — нода не в сети или её нужно обновить",
  "{v1} would have no AmneziaWG field left — make it a WireGuard interface instead": "у {v1} не останется ни одного поля AmneziaWG — вместо этого сделайте его интерфейсом WireGuard",
  "{v1} would have no AmneziaWG 3.1 field left — switch it to AmneziaWG 2.0 instead": "у {v1} не останется ни одного поля AmneziaWG 3.1 — вместо этого переключите его на AmneziaWG 2.0",
  "{v1}: Jc, Jmin and Jmax go together — set all three, or all three to none": "{v1}: Jc, Jmin и Jmax задаются вместе — укажите все три или все три сделайте пустыми",
  "{v1}: header protection needs S1–S4 — {v2} cannot be none while it is on": "{v1}: защите заголовков нужны S1–S4 — {v2} не может быть пустым, пока она включена",
  "{v1}: S2 must not be S1 + 56 — the two handshake messages would be the same size": "{v1}: S2 не может быть равен S1 + 56 — два сообщения рукопожатия окажутся одного размера",
  "{v1}: every AmneziaWG field is none — leave at least one, or use WireGuard interfaces": "{v1}: все поля AmneziaWG пустые — оставьте хотя бы одно или используйте интерфейсы WireGuard",
  "{v1}: AmneziaWG 3.1 links need S1–S4 for header protection — the mesh AWG params set {v2} to none": "{v1}: линкам AmneziaWG 3.1 нужны S1–S4 для защиты заголовков, а в параметрах AWG меша {v2} пустые",
  "{v1} has generated values: {v2} cannot hold an empty AmneziaWG field yet — it is offline or needs an update": "{v1} получили сгенерированные значения: {v2} пока не может хранить пустое поле AmneziaWG — нода не в сети или её нужно обновить",
  "{v1} has generated values where its AWG params say none — a link keeps the values it was made with until it is rebuilt; {v2}": "{v1} получили сгенерированные значения, хотя в параметрах AWG этого линка они пустые, — линк сохраняет значения, с которыми создан, пока его не пересоберут; {v2}",
  "{v1}: wait for the node to report this interface, then set a field to none": "{v1}: дождитесь, пока нода сообщит об этом интерфейсе, затем делайте поле пустым",
  "the interface defaults": "параметры интерфейсов по умолчанию",
  "the mesh AWG params": "параметры AWG меша",
  "the mesh link type": "тип меш-линков",
  "Jc, Jmin and Jmax go together — set all three to -, or none of them.": "Jc, Jmin и Jmax задаются вместе — поставьте - во все три или ни в одно.",
  "Every field is - — leave at least one, or use WireGuard interfaces.": "Во всех полях стоит - — оставьте хотя бы одно или используйте интерфейсы WireGuard.",
  "ContentPaddingAddition is none while RandomTrailers is on — every small packet is padded about five times over.": "ContentPaddingAddition пустой, а RandomTrailers включён — каждый маленький пакет раздувается примерно в пять раз.",
  "Change {what} and remove {v1}?": "Изменить {what} и убрать {v1}?",
  "Remove {v1}?": "Убрать {v1}?",
  "Type - in a cell to remove that line — every device re-imports, as with any change here outside I1–I5.": "Введите - в ячейку, чтобы убрать эту строку — каждому устройству придётся заново импортировать конфигурацию, как и при любом изменении здесь, кроме I1–I5.",
  "Type - in a cell for no such line on the interfaces made from these; a blank cell stays automatic.": "Введите - в ячейку, чтобы у интерфейсов, созданных с этими значениями, такой строки не было; пустая ячейка остаётся автоматической.",
  "Type - in a cell for no such line on the links made from these; a blank cell stays automatic.": "Введите - в ячейку, чтобы у линков, созданных с этими значениями, такой строки не было; пустая ячейка остаётся автоматической.",
  "{v1} is a plain WireGuard interface — only an AmneziaWG interface can switch to AmneziaWG 3.1": "{v1} — интерфейс обычного WireGuard; на AmneziaWG 3.1 можно перевести только интерфейс AmneziaWG",
  "{v1} must be 12 or more while header protection is on": "{v1}: при включённой защите заголовков нужно 12 или больше",
  "{v1} must be a number or a range like 10-100": "{v1}: нужно число или диапазон вроде 10-100",
  "{v1} must be on or off": "{v1}: нужно on или off",
  "{v1} proxies cannot point at {v2}: it runs AmneziaWG 3.1, and their app ({v3}) carries AmneziaWG 2.0 only — point it at a 2.0 interface": "Прокси {v1} не могут указывать на {v2}: он работает на AmneziaWG 3.1, а их приложение ({v3}) понимает только AmneziaWG 2.0 — направьте прокси на интерфейс 2.0",
  "{v1}: its AmneziaWG kernel module is {v2} — an AmneziaWG 3.1 interface needs 3.1": "{v1}: модуль ядра AmneziaWG здесь версии {v2}, а интерфейсу AmneziaWG 3.1 нужен 3.1",
  "{v1}: its awg tools are AmneziaWG {v2} — an AmneziaWG 3.1 interface needs 3.1": "{v1}: утилиты awg здесь версии AmneziaWG {v2}, а интерфейсу AmneziaWG 3.1 нужны 3.1",
  "{v1}: its userspace AmneziaWG (amneziawg-go), which this interface would run on, is {v2} — an AmneziaWG 3.1 interface needs 3.1": "{v1}: пользовательский AmneziaWG (amneziawg-go), на котором работал бы этот интерфейс, версии {v2}, а интерфейсу AmneziaWG 3.1 нужен 3.1",
  "{v1}: this node does not report its AmneziaWG version — update it": "{v1}: нода не сообщает свою версию AmneziaWG — обновите её",
  "{v1}: AmneziaWG 3.1 is installed, but the kernel module in use is still {v2} — load it now, or it loads at the next reboot if the kernel accepts it; the node page says why when it does not": "{v1}: AmneziaWG 3.1 установлен, но в работе всё ещё модуль ядра {v2} — загрузите его сейчас, или он загрузится при следующей перезагрузке, если ядро его примет; если не примет, страница ноды скажет почему",
  "{v1} has not answered the request to load the AmneziaWG module — it may be offline, or on a version without it": "{v1} не ответила на запрос загрузить модуль AmneziaWG — возможно, она не в сети или на версии, где этого ещё нет",
  "{v1}: AmneziaWG {v2} is loaded — every AmneziaWG interface is back on the kernel module": "{v1}: AmneziaWG {v2} загружен — все интерфейсы AmneziaWG снова работают на модуле ядра",
  "{v1}: AmneziaWG {v2} is loaded, but not every interface came back on it — on the userspace fallback: {v3}; down: {v4}": "{v1}: AmneziaWG {v2} загружен, но на нём поднялись не все интерфейсы — на пользовательском AmneziaWG: {v3}; не поднялись: {v4}",
  "{v1}: the new AmneziaWG module did not load — its interfaces run on the userspace fallback until the next reboot": "{v1}: новый модуль AmneziaWG не загрузился — до следующей перезагрузки её интерфейсы работают на пользовательском AmneziaWG",
  "{v1}: the new AmneziaWG module did not load — on the userspace fallback: {v2}; down: {v3}": "{v1}: новый модуль AmneziaWG не загрузился — на пользовательском AmneziaWG: {v2}; не поднялись: {v3}",
  "{v1}: nothing was changed — this node has no userspace AmneziaWG (amneziawg-go) to fall back on if the new module did not load": "{v1}: ничего не изменено — на ноде нет пользовательского AmneziaWG (amneziawg-go), на котором работали бы интерфейсы, если новый модуль не загрузится",
  "{v1}: AmneziaWG 3.1 is installed, but the kernel module in use is still {v2} — it loads at the next reboot if the kernel accepts it (the node page says why when it does not). It cannot be loaded now: this node has no userspace AmneziaWG (amneziawg-go) to run its interfaces on if the new module did not load": "{v1}: AmneziaWG 3.1 установлен, но в работе всё ещё модуль ядра {v2} — 3.1 загрузится при следующей перезагрузке, если ядро его примет (если не примет, страница ноды скажет почему). Загрузить его сейчас нельзя: на ноде нет пользовательского AmneziaWG (amneziawg-go), на котором работали бы её интерфейсы, если новый модуль не загрузится",
  "{v1}: the AmneziaWG module could not be unloaded — every interface was brought back as it was": "{v1}: модуль AmneziaWG не удалось выгрузить — все интерфейсы возвращены как были",
  "{v1}: nothing was changed — its awg tools cannot drive the new module": "{v1}: ничего не изменено — её утилиты awg не умеют работать с новым модулем",
  "{v1}: nothing was changed — nothing would bring back {v2}": "{v1}: ничего не изменено — нечем снова поднять {v2}",
  "{v1}: nothing was changed — an AmneziaWG device lives in another network namespace": "{v1}: ничего не изменено — устройство AmneziaWG есть в другом сетевом пространстве имён",
  "{v1}: nothing was changed — the installed module is not newer than the one in use": "{v1}: ничего не изменено — установленный модуль не новее работающего",
  "{v1}: the AmneziaWG module was not loaded — {v2}": "{v1}: модуль AmneziaWG не загружен — {v2}",
  "{v1} has no newer AmneziaWG module to load": "{v1}: нет более нового модуля AmneziaWG, который можно загрузить",
  "{v1}: nothing was changed — the node could not record the request (its state directory is not writable)": "{v1}: ничего не изменено — нода не смогла записать запрос (каталог её состояния недоступен для записи)",
  "{v1}: nothing was changed — the node cannot check its other network namespaces (lsns or nsenter is missing)": "{v1}: ничего не изменено — нода не может проверить свои другие сетевые пространства имён (нет lsns или nsenter)",
  "lsns or nsenter is missing, so the other network namespaces cannot be checked": "нет lsns или nsenter, поэтому другие сетевые пространства имён проверить нельзя",
  "no amneziawg-go to fall back on if the new module would not load": "нет amneziawg-go, на который можно перейти, если новый модуль не загрузится",
  // rules whose exit node is offline (q189 FLA-F1)
  "Routing on this node sends traffic out through {v1}, which is offline — that traffic is refused until {v1} is back": "Маршрутизация этой ноды отправляет трафик через {v1}, а она не в сети, — этот трафик отклоняется, пока {v1} не вернётся",
  // a block list the panel could not hand a node its caps for (no provider catalog, an older node) — q189 D12-OBS-1
  "{v1}: not filtered yet on {v2} — waiting for the provider catalog, or for this node's update.": "{v1}: пока не фильтруется на {v2} — ждёт каталог провайдеров или обновление ноды.",
  "Load AmneziaWG 3.1 · {name}": "Загрузить AmneziaWG 3.1 · {name}",
  "Load now": "Загрузить сейчас",
  "Every AmneziaWG interface on {name} restarts on the new kernel module. Connected devices lose traffic for about 15 seconds while they reconnect; nothing else changes. Or leave it: the module loads at the next reboot if the kernel accepts it; the node page says why when it does not.": "Все интерфейсы AmneziaWG на {name} перезапустятся на новом модуле ядра. Подключённые устройства примерно на 15 секунд потеряют трафик, пока переподключаются; больше ничего не меняется. Или оставьте как есть: модуль загрузится при следующей перезагрузке, если ядро его примет; если не примет, страница ноды скажет почему.",
  "Loading the AmneziaWG module on {name}…": "Загружается модуль AmneziaWG на {name}…",
  "the kernel module is the host's — load it on the host": "модуль ядра принадлежит хосту — загрузите его на хосте",
  "the AmneziaWG kernel module is not loaded": "модуль ядра AmneziaWG не загружен",
  "an AmneziaWG device lives in network namespace ": "устройство AmneziaWG есть в сетевом пространстве имён ",
  "no unit or configuration brings back: ": "нет юнита или конфигурации, чтобы снова поднять: ",
  "the kernel module could not be unloaded — every interface was brought back as it was": "модуль ядра не удалось выгрузить — все интерфейсы возвращены как были",
  "tls pin malformed": "закрепление TLS повреждено",
  "{v1} serves an app that carries AmneziaWG 2.0 only — AmneziaWG 3.1 interfaces are hidden.": "Прокси {v1} обслуживают приложение, которое понимает только AmneziaWG 2.0, — интерфейсы AmneziaWG 3.1 скрыты.",
  "{v1} runs AmneziaWG 3.1, and this proxy's app carries AmneziaWG 2.0 only — its clients cannot connect. Point it at a 2.0 interface.": "Интерфейс {v1} на AmneziaWG 3.1, а приложение этого прокси понимает только AmneziaWG 2.0 — его клиенты не подключатся. Направьте прокси на интерфейс 2.0.",
  "tag|2.0 app": "приложение 2.0",
  "Waiting for the node to apply it — until then its clients keep working on the old config, and new QR codes already show the new one.": "Ждём, пока нода применит переключение, — до тех пор её клиенты работают на старом конфиге, а новые QR-коды уже показывают новый.",
  "tag|switching to 3.1": "переход на 3.1",
  "tag|switching to 2.0": "переход на 2.0",
  "tag|switching": "переход",
  // csqtt versions (docs/CSQTT-LINES-PLAN.md): which csqtt a server runs, switchable both ways while its users stay
  "Version": "Версия",
  "MRTT: needs an MRTT app on every device — the MRTT app or RawlineMobile (Android), Rawline (Windows, Linux, macOS). The iPhone app does not connect to it.":
    "MRTT: на каждом устройстве нужно приложение для MRTT — MRTT или RawlineMobile (Android), Rawline (Windows, Linux, macOS). Приложение для iPhone к нему не подключается.",
  "The server restarts on MRTT. Passwords stay the same for its {v1}, but each needs an MRTT app (the MRTT app or RawlineMobile on Android, Rawline on a computer) and a new link. If MRTT won't start, the node puts the server back on {v2} by itself.":
    "Сервер перезапустится на MRTT. У него {v1}: пароли сохранятся, но на каждом нужны приложение для MRTT (MRTT или RawlineMobile на Android, Rawline на компьютере) и новая ссылка. Если MRTT не запустится, нода сама вернёт сервер на {v2}.",
  "Stable. For the csqtt {v1} apps.": "Стабильная. Для приложений csqtt {v1}.",
  "Needs the csqtt {v1} app on every device. Apps for {v2} do not connect to it.": "Нужно приложение csqtt {v1} на каждом устройстве. Приложения {v2} к ней не подключатся.",
  "Update this node to run another csqtt version.": "Чтобы запускать другую версию csqtt, обновите эту ноду.",
  "Update this node to run {v1}.": "Чтобы запустить {v1}, обновите эту ноду.",
  "Switch to {v1}?": "Перейти на {v1}?",
  "Switch to {v1}": "Перейти на {v1}",
  "The server restarts on {v1}. Passwords stay the same for its {v2}, but each needs an app for {v1} and a new link: the {v3} link does not connect to it. If {v1} won't start, the node puts the server back on {v3} by itself.": "Сервер перезапустится на {v1}. У него {v2}: пароли сохранятся, но на каждом нужны приложение для {v1} и новая ссылка — по ссылке {v3} к нему не подключиться. Если {v1} не запустится, нода сама вернёт сервер на {v3}.",
  "The server restarts on {v1}. Passwords stay the same for its {v2}, but each needs an app for {v1} and a new link: the MRTT app cannot connect to it. If {v1} won't start, the node puts the server back on MRTT by itself.": "Сервер перезапустится на {v1}. У него {v2}: пароли сохранятся, но на каждом нужны приложение для {v1} и новая ссылка — приложение MRTT к нему не подключится. Если {v1} не запустится, нода сама вернёт сервер на MRTT.",
  "The server restarts on {v1}. If it won't start, the node puts the server back on {v2} by itself.": "Сервер перезапустится на {v1}. Если он не запустится, нода сама вернёт сервер на {v2}.",
  "The iPhone app (Anton48) does not connect to {v1}: iPhone users lose access.": "Приложение для iPhone (Anton48) не подключается к {v1}: пользователи iPhone потеряют доступ.",
  "The iPhone app (Anton48) does not connect to {v1}: iPhone users lose access until you switch back.": "Приложение для iPhone (Anton48) не подключается к {v1}: пользователи iPhone потеряют доступ, пока вы не переключите сервер обратно.",
  "Moving to {v1} on the node's next sync": "Переход на {v1} при следующей синхронизации ноды",
  "tag|switch failed": "переход не удался",
  "Switch to {v1} failed": "Переход на {v1} не удался",
  "Switching to {v1} failed: {v2}. The server is back on {v3}. Restart the service to try again, or pick {v3} to stay there.": "Переход на {v1} не удался: {v2}. Сервер снова на {v3}. Перезапустите службу, чтобы попробовать ещё раз, или выберите {v3}, чтобы остаться на ней.",
  "it did not start": "он не запустился",
  // WDTT fork switch (1.8.12 item 23): every WDTT fork speaks one wire, so users keep their links and apps
  "Devices keep their passwords, links and apps: every WDTT fork speaks the same protocol.": "Устройства сохранят пароли, ссылки и приложения: все форки WDTT говорят на одном протоколе.",
  "The server restarts on {v1}. Passwords, links and apps stay the same for its {v2}: a device online now loses the connection for up to half a minute and carries on by itself. If {v1} won't start, the node puts the server back on {v3} by itself.": "Сервер перезапустится на {v1}. У него {v2}: пароли, ссылки и приложения сохранятся, а устройство, подключённое сейчас, потеряет связь до полуминуты и продолжит само. Если {v1} не запустится, нода сама вернёт сервер на {v3}.",
  "The server restarts on {v1}. Passwords, links and apps stay the same for its {v2}, but a device online now must turn the VPN off and on once: {v1} does not resume a connection that was running before it restarted. If {v1} won't start, the node puts the server back on {v3} by itself.": "Сервер перезапустится на {v1}. У него {v2}: пароли, ссылки и приложения сохранятся, но на устройстве, подключённом сейчас, нужно один раз выключить и включить VPN: {v1} не возобновляет соединение, начатое до его перезапуска. Если {v1} не запустится, нода сама вернёт сервер на {v3}.",
  "Its extra flags ({v1}) are removed: they are {v2}'s.": "Его дополнительные флаги ({v1}) удаляются: это флаги {v2}.",
  "RAW turns off: {v1} has none. A device set to RAW connects again once its app is set back to the normal mode.": "RAW выключится: у {v1} его нет. Устройство в режиме RAW снова подключится, когда в его приложении вернут обычный режим.",
  "Passwords stay the same for its {v1}, but each needs an app for {v2} and a new link.":
    "У него {v1}: пароли сохранятся, но на каждом нужны приложение для {v2} и новая ссылка.",
  "Passwords stay the same for its {v1}, but each needs an MRTT app (the MRTT app or RawlineMobile on Android, Rawline on a computer) and a new link.":
    "У него {v1}: пароли сохранятся, но на каждом нужны приложение для MRTT (MRTT или RawlineMobile на Android, Rawline на компьютере) и новая ссылка.",
  "Passwords stay the same for its {v1}, but each needs an app for {v2} and a new link: the MRTT app cannot connect to it.":
    "У него {v1}: пароли сохранятся, но на каждом нужны приложение для {v2} и новая ссылка — приложение MRTT к нему не подключится.",
  "The server is stopped: it moves to {v1} now and starts on {v1} when you start it. Nothing checks {v1} before then.":
    "Сервер остановлен: он переходит на {v1} сейчас и запустится на {v1}, когда вы его включите. До этого {v1} никто не проверяет.",
  "This node hasn't reported since the panel started. Try again in a few seconds.":
    "Нода ещё не присылала отчёт с запуска панели. Попробуйте через несколько секунд.",
  "Switching a WDTT server's fork": "Смена форка сервера WDTT",
  "wdtt|Switching to {v1} failed on this copy: {v2}. It stays on {v3} and tries {v1} again when a new build is published.":
    "Переход на {v1} на этой копии не удался: {v2}. Она остаётся на {v3} и попробует {v1} снова, когда выйдет новая сборка.",
  "wdtt|Switching to {v1} failed: {v2}. The server is back on {v3}. Restart the service to try again, or pick {v3} to stay there.": "Переход на {v1} не удался: {v2}. Сервер снова на {v3}. Перезапустите службу, чтобы попробовать ещё раз, или выберите {v3}, чтобы остаться на нём.",
  // csqtt 2.5 App routing (docs/CSQTT-APP-ROUTING-PLAN.md): one rule per server, sent to every user's app on connect
  "App routing": "Маршрутизация приложений",
  "Apps": "Приложения",
  "Domains": "Домены",
  "built-in list": "встроенный список",
  "These go direct": "Эти — напрямую",
  "Only these use the tunnel": "Через туннель — только эти",
  "Every app uses the tunnel": "Все приложения — через туннель",
  "Every app except these": "Все приложения, кроме этих",
  "Only these apps": "Только эти приложения",
  "Android app IDs, one per line — the part after id= in the app's Google Play link.": "Идентификаторы приложений Android, по одному в строке — часть после id= в ссылке на приложение в Google Play.",
  "One per line. Subdomains are included.": "По одному в строке. Поддомены включаются.",
  "Remove App routing?": "Удалить маршрутизацию приложений?",
  "Remove and save": "Удалить и сохранить",
  "Its App routing is removed: {v1} has none.": "Маршрутизация приложений этого сервера удаляется: в {v1} её нет.",
  "The panel offers no way back to {v1} afterwards.": "Вернуть его потом на {v1} в панели нельзя.",
  "Also the built-in list of Russian sites (about 500 domains)": "И встроенный список российских сайтов (около 500 доменов)",
  "Also the built-in list of Russian apps (about 60 apps)": "И встроенный список российских приложений (около 60 приложений)",
  "Apps that usually work better directly: Russian banks, maps, shops, government services.": "Приложения, которым обычно лучше напрямую: российские банки, карты, магазины, госуслуги.",
  "Russian apps": "российские приложения",
  "One IPv4 address, network or range (a-b) per line.": "Один IPv4-адрес, сеть или диапазон (a-b) в строке.",
  "App routing: not a valid setting": "Маршрутизация приложений: недопустимая настройка",
  "App routing: at most {v1} apps": "Маршрутизация приложений: не больше {v1} приложений",
  "App routing: at most {v1} domains": "Маршрутизация приложений: не больше {v1} доменов",
  "App routing: at most {v1} addresses": "Маршрутизация приложений: не больше {v1} адресов",
  "App routing: {v1} is not an Android app ID (like org.telegram.messenger)": "Маршрутизация приложений: {v1} — не идентификатор приложения Android (вроде org.telegram.messenger)",
  "App routing: {v1} is not a domain (a full name, like ya.ru)": "Маршрутизация приложений: {v1} — не домен (нужно полное имя, вроде ya.ru)",
  "App routing: {v1} is an address — list it under Addresses": "Маршрутизация приложений: {v1} — это адрес, укажите его в разделе «Адреса»",
  "App routing: these addresses cover every address — everything would go outside the tunnel": "Маршрутизация приложений: эти адреса покрывают все адреса — весь трафик пойдёт мимо туннеля",
  "App routing: {v1} — the app routes IPv4 addresses only": "Маршрутизация приложений: {v1} — приложение маршрутизирует только IPv4-адреса",
  "App routing: {v1} is not an IP address or range": "Маршрутизация приложений: {v1} — не IP-адрес и не диапазон",
  "App routing: list at least one app to send through the tunnel": "Маршрутизация приложений: укажите хотя бы одно приложение для туннеля",
  "App routing: list at least one domain to send through the tunnel": "Маршрутизация приложений: укажите хотя бы один домен для туннеля",
  "App routing: list at least one address to send through the tunnel": "Маршрутизация приложений: укажите хотя бы один адрес для туннеля",
  "App routing: this rule is {v1} bytes as MRTT receives it — over MRTT's limit of {v2}; shorten its lists": "Маршрутизация приложений: в MRTT это правило занимает {v1} байт — больше его предела в {v2}; сократите списки",
  // App routing exceptions (docs/CSQTT-APP-ROUTING-WHO-PLAN.md)
  "Exceptions": "Исключения",
  "Own rule": "Своё правило",
  "No App routing": "Без маршрутизации приложений",
  "Add exception": "Добавить исключение",
  "Edit exception": "Изменить исключение",
  "Remove exception": "Убрать исключение",
  "At most {v1} exceptions.": "Не больше {v1} исключений.",
  "nobody — they no longer exist": "никто — их больше нет",
  "Chosen people get their own rule, or none. A device's exception beats its user's, and a user's beats a group's; a person in two groups gets the upper one. Applies at each user's next connect.": "Выбранные люди получают своё правило или никакого. Исключение устройства сильнее исключения его пользователя, а пользователя — группы; человек из двух групп получает верхнее. Действует со следующего подключения каждого пользователя.",
  "Exceptions need a node update — until then everyone gets the server rule.": "Для исключений нужно обновить ноду — до тех пор все получают правило сервера.",
  "{devices} on this server": "{devices} на этом сервере",
  "Choose at least one person, group or device.": "Выберите хотя бы одного человека, группу или устройство.",
  "Used instead of the server's rule.": "Действует вместо правила сервера.",
  "Everything they send uses the tunnel, whatever the server's rule says.": "Весь их трафик идёт через туннель, что бы ни говорило правило сервера.",
  "App routing: at most {v1} exceptions": "Маршрутизация приложений: не больше {v1} исключений",
  "Exception {v1}: choose at least one person, group or device": "Исключение {v1}: выберите хотя бы одного человека, группу или устройство",
  "Exception {v1}: {v2}": "Исключение {v1}: {v2}",
  "Switching a csqtt server's version": "Смена версии сервера csqtt",
  "tag|update node": "обновите ноду",
  "This node can't run {v1} — update the node": "Эта нода не умеет запускать {v1} — обновите ноду",
  "This node can't run {v1}, so the server stays on {v2}. Update the node, or pick {v2}.": "Эта нода не умеет запускать {v1}, поэтому сервер остаётся на {v2}. Обновите ноду или выберите {v2}.",
  "{v1} is a fork, not a version — choose it as the server's fork": "{v1} — это форк, а не версия: выберите его как форк сервера",
  "a {v1} server can't be taken over — create one from the panel": "сервер {v1} нельзя взять под управление — создайте его в панели",
  "This server runs {v1}, which can't be taken over: create one from the panel instead.": "На этом сервере работает {v1} — такой сервер нельзя взять под управление: создайте его в панели.",
  "{v1} isn't a version this panel offers": "{v1} — не та версия, которую предлагает эта панель",
  "this node can't read a {v1} server's settings yet, and taking it over would switch its protection off — update the node first (its page offers \"update node to …\")":
    "эта нода пока не умеет читать настройки сервера {v1}, и при захвате его защита выключилась бы — сначала обновите ноду (на её странице есть «обновить ноду до …»)",
  "this server runs csqtt {v1}, and this node would start an older version in its place, cutting off its devices: csqtt is held at an older version here, or the node's failover server hasn't been set up yet. Let csqtt update on this node, or finish setting up the failover server, then try again":
    "на этом сервере csqtt {v1}, а нода запустила бы вместо него версию старее, и его устройства перестали бы подключаться: csqtt здесь закреплён на старой версии или нода-резерв этой ноды ещё не настроена. Дайте csqtt обновиться на этой ноде или закончите настройку ноды-резерва и попробуйте снова",
  "this node can't take over a WDTT server safely yet — update the node first (its page offers \"update node to …\")":
    "эта нода пока не умеет безопасно принимать сервер WDTT — сначала обновите ноду (на её странице есть «обновить ноду до …»)",
  "this node can't run {v1} yet — update the node first (its page offers \"update node to …\")": "эта нода пока не умеет запускать {v1} — сначала обновите ноду (на её странице есть «обновить ноду до …»)",
  "The panel's QR codes show the new config at once; each device still has to import it.": "QR-коды панели сразу показывают новый конфиг; импортировать его каждому устройству всё равно нужно.",
  // Settings → Interfaces: the AmneziaWG 3.1 defaults (the six values a 3.1 create or switch takes)
  "val|per interface": "свой у каждого",
  "Each interface gets a key of its own — one key shared by every interface would protect nothing.": "У каждого интерфейса свой ключ — один ключ на все интерфейсы ничего бы не защищал.",
  "On for every AmneziaWG 3.1 interface the panel sets up.": "Включено у каждого интерфейса AmneziaWG 3.1, который настраивает панель.",
  "Changes only through the version switch — every device has to re-import after it.": "Меняется только переключением версии — после него каждому устройству нужно заново импортировать конфиг.",
  "Given to an interface when it is created on 3.1 or switched to it; one already on 3.1 keeps its own. A blank cell is Amnezia's default.": "Их получает интерфейс, который создают на 3.1 или переводят на 3.1; интерфейс, уже работающий на 3.1, сохраняет свои. Пустая ячейка — значение Amnezia по умолчанию.",
  // Per-person rules (ROUTING-PEERS-MESH-PLAN §7.1–7.2, §7.4): a rule for chosen people, groups and devices
  "Rule settings": "Настройки правила",
  "Leaves by": "Выход через",
  "For whom": "Для кого",
  "Everyone on this interface": "Все на этом интерфейсе",
  "Chosen people and devices": "Выбранные люди и устройства",
  "Add a person, group or device…": "Добавить человека, группу или устройство…",
  "Devices here": "Устройства здесь",
  "col|User, group or device": "Пользователь, группа или устройство",
  "Can't be told apart on this build — the rule doesn't apply to it.": "На этой сборке это устройство не отличить от других — правило к нему не применяется.",
  "Not connected yet — the rule applies once it connects.": "Ещё не подключалось — правило заработает после подключения.",
  "None of the chosen people has a device on this interface — the rule routes nothing until one does.": "Ни у кого из выбранных нет устройства на этом интерфейсе — правило ничего не направляет, пока оно не появится.",
  "Choose at least one person or device, or pick “Everyone on this interface”.": "Выберите хотя бы одного человека или устройство либо «Все на этом интерфейсе».",
  "Kernel SNI on this node can't match hostnames for chosen people — only this rule's IP addresses and networks apply here. Switch to Hybrid SNI to match them.":
    "Kernel SNI на этой ноде не умеет сопоставлять имена хостов для выбранных людей — здесь действуют только IP-адреса и сети этого правила. Переключите ноду на Hybrid SNI, чтобы они работали.",
  "{devices} not covered": "не охвачено: {devices}",
  "{devices} · {v1} not covered": "{devices} · не охвачено: {v1}",
  "{devices} in the rule": "в правиле: {devices}",
  "{v1} chosen": "Выбрано: {v1}",
  "Remove {name}": "Убрать {name}",
  "a device that no longer exists": "устройство, которого больше нет",
  // …and the panel's refusals and the node card's line for them
  "“For whom” must list users, groups or devices": "«Для кого» должно перечислять пользователей, группы или устройства",
  "“Everything else” applies to everyone on the interface": "«Всё остальное» действует на всех на интерфейсе",
  "A chosen user, group or device no longer exists — reload and choose again": "Выбранного пользователя, группы или устройства больше нет — перезагрузите страницу и выберите снова",
  "This browser tab is older than the panel — reload it before saving routing.": "Эта вкладка старее панели — перезагрузите её перед сохранением маршрутизации.",
  "{v1} needs an update to route per person — these rules apply to nobody there until it is.": "{v1} нужно обновить для маршрутизации по людям — до обновления эти правила там ни на кого не действуют.",
  // Ports on a routing rule (1.8.11 S6, NEVER-BLOCK-AND-PORT-RULES B)
  "{v1} needs an update to route by port — rules with ports don't apply there until it is.": "{v1} нужно обновить для маршрутизации по портам — до обновления правила с портами там не действуют.",
  "A node's default rules can't name ports — set them on an interface's rule": "В правилах ноды по умолчанию нельзя указать порты — задайте их в правиле интерфейса",
  "“Everything else” applies to every port — use a rule to 0.0.0.0/0 with ports": "«Всё остальное» действует на все порты — используйте правило на 0.0.0.0/0 с портами",
  "Ports: “Any” protocol needs at least one port": "Порты: для протокола «Любой» нужен хотя бы один порт",
  "proto|Any": "Любой",
  "Ports: at most 32 ports or ranges": "Порты: не больше 32 портов или диапазонов",
  "Ports: write ports and ranges from 1 to 65535, like 443, 8000-8100": "Порты: укажите порты и диапазоны от 1 до 65535, например 443, 8000-8100",
  "This node drops QUIC (UDP 443) before any rule, so web browsers fall back to TCP — this rule never sees UDP 443.": "Эта нода отбрасывает QUIC (UDP 443) до всех правил, и браузеры переходят на TCP — UDP 443 до этого правила не доходит.",
  "With Force DNS this node answers port 53 itself, whatever this rule says.": "С Force DNS эта нода сама отвечает на порт 53, что бы ни говорило это правило.",
  "This rule drops your clients' DNS to these addresses before Force DNS can answer it.": "Это правило отбрасывает DNS ваших клиентов к этим адресам раньше, чем Force DNS успевает ответить.",
  "This interface's QUIC filter drops UDP 443 before any rule — this rule never sees it.": "Фильтр QUIC этого интерфейса отбрасывает UDP 443 до всех правил — это правило его не видит.",
  "This interface's SMTP filter drops TCP 25 before any rule — this rule never sees it.": "Фильтр SMTP этого интерфейса отбрасывает TCP 25 до всех правил — это правило его не видит.",
  "Kernel SNI reads site names on TCP 443 only — on the other ports only this rule's addresses and networks apply.": "Kernel SNI читает имена сайтов только на TCP 443 — на остальных портах действуют только адреса и сети этого правила.",
  "On Hybrid SNI a Block by site name acts on TCP 443 only — on other ports it blocks only this rule's addresses and networks.": "В Hybrid SNI блокировка по имени сайта действует только на TCP 443 — на других портах она блокирует только адреса и сети этого правила.",
  "These ports can't be read, so this rule applies nowhere — open it and set them again.": "Эти порты не читаются, поэтому правило нигде не действует — откройте его и задайте порты заново.",
  "ports unreadable": "порты не читаются",
  "Choose a protocol.": "Выберите протокол.",
  "Kernel SNI reads site names on TCP 443 only — on these ports only this rule's addresses and networks apply.": "Kernel SNI читает имена сайтов только на TCP 443 — на этих портах действуют только адреса и сети этого правила.",
  "Hybrid SNI learns a site's addresses from its web connections — on other ports this rule matches the addresses already learned.": "Hybrid SNI узнаёт адреса сайта по его веб-соединениям — на других портах это правило срабатывает на уже известные адреса.",
  "TCP and UDP": "TCP и UDP",
  "every {proto} port": "все порты {proto}",
  "Only this traffic takes the rule — the rest goes on to the rules below.": "Правило берёт только этот трафик — остальной идёт к правилам ниже.",
  "A Block to every address (0.0.0.0/0) stops each new connection before its site name is read, so the rules above it that match by site name never take effect: those sites are blocked too. Route them by address instead, or give the Block ports that leave out TCP 443.": "Блокировка всех адресов (0.0.0.0/0) обрывает каждое новое соединение до того, как прочитано имя сайта, поэтому правила выше, которые выбирают по имени сайта, не срабатывают: эти сайты тоже блокируются. Направляйте их по адресу или задайте блокировке порты без TCP 443.",
  "all ports — or 443, 8000-8100": "все порты — или 443, 8000-8100",
  "“Any” with no port is every connection — choose TCP or UDP, or name a port.": "«Любой» без порта — это любое соединение: выберите TCP или UDP или укажите порт.",
  "At most 32 ports or ranges.": "Не больше 32 портов или диапазонов.",
  "Write ports and ranges from 1 to 65535, like 443, 8000-8100.": "Укажите порты и диапазоны от 1 до 65535, например 443, 8000-8100.",
  "Only {ports} to this destination takes the rule — the rest goes on to the rules below.": "Правило берёт только {ports} к этому назначению — остальное идёт к правилам ниже.",
  "Every port. Choose TCP or UDP, or name ports, to narrow the rule.": "Все порты. Выберите TCP или UDP или укажите порты, чтобы сузить правило.",
  "rows must be a list of selections": "rows должен быть списком выборок",
  // The exit IP (ROUTING-PEERS-MESH-PLAN §7.1–7.2, §7.4, D6): which of the far node's addresses this interface's traffic leaves it by
  "As address": "С адреса",
  "Auto ({v1}'s default)": "Авто (по умолчанию для {v1})",
  "Every rule that sends this interface through {v1} leaves as this address.": "Все правила, которые отправляют этот интерфейс через {v1}, выходят с этого адреса.",
  "Everything this interface sends straight out of {v1} leaves as this address.": "Всё, что этот интерфейс отправляет напрямую с {v1}, выходит с этого адреса.",
  "{v1} hasn't reported its addresses yet — type one it has, or leave this on Auto.": "{v1} ещё не сообщил свои адреса — введите один из его адресов или оставьте «Авто».",
  "{v1} isn't reporting this address. Traffic on this rule leaves it with a source it can't receive replies on, so it goes nowhere until the address is back or you choose another.":
    "{v1} не сообщает этот адрес. Трафик этого правила выйдет с адреса, на который ноде не придут ответы, и никуда не дойдёт, пока адрес не вернётся или пока вы не выберете другой.",
  "as {v1}": "с {v1}",
  // …and the panel's refusals for it
  "the exit address must be an IPv4 address": "адрес выхода должен быть адресом IPv4",
  "the exit address must name another node in this panel": "адрес выхода должен указывать на другую ноду этой панели",
  "the exit addresses must be given per node": "адреса выхода должны задаваться по нодам",
  // The node's default made smart (ROUTING-PEERS-MESH-PLAN §7.3, §7.4, D2/D9/D11): one rule list for its own clients and the
  // traffic other nodes cascade out through it
  "This node's own clients": "Только клиенты этой ноды",
  "Traffic cascaded in from other nodes": "Только трафик с других нод",
  "All — this node's clients and traffic cascaded in": "Все — клиенты этой ноды и трафик с других нод",
  "chip|own clients": "свои клиенты",
  "chip|cascaded in": "с других нод",
  "aud|Everyone": "Все",
  "aud|Own clients": "Свои клиенты",
  "aud|Cascaded in": "С других нод",
  "Traffic that came from {node} skips this rule — it would go back where it came from.":
    "Трафик, пришедший с {node}, пропускает это правило — иначе он вернулся бы туда, откуда пришёл.",
  "Kernel SNI on this node can't match hostnames for traffic cascaded in — only IP addresses and networks apply to it.":
    "Kernel SNI на этой ноде не умеет сопоставлять имена хостов для трафика с других нод — к нему применяются только IP-адреса и сети.",
  "Every rule that sends {iface} through {node} leaves as {addr}.":
    "Все правила, которые отправляют {iface} через {node}, выходят с адреса {addr}.",
  "Every rule that sends {iface} through {node} leaves as {node}'s default address.":
    "Все правила, которые отправляют {iface} через {node}, выходят с адреса по умолчанию ноды {node}.",
  "Everything {iface} sends straight out of {node} leaves as {addr}.":
    "Всё, что {iface} отправляет напрямую с {node}, выходит с адреса {addr}.",
  "Everything {iface} sends straight out of {node} leaves as {node}'s default address.":
    "Всё, что {iface} отправляет напрямую с {node}, выходит с адреса по умолчанию ноды {node}.",
  "Every rule of this node's default that sends traffic through {node} leaves as {addr}.":
    "Все правила по умолчанию этой ноды, которые отправляют трафик через {node}, выходят с адреса {addr}.",
  "Every rule of this node's default that sends traffic through {node} leaves as {node}'s default address.":
    "Все правила по умолчанию этой ноды, которые отправляют трафик через {node}, выходят с адреса по умолчанию ноды {node}.",
  "Routes {ifaces} here and the traffic {sources} send out through this node.":
    "Направляет {ifaces} этой ноды и трафик, который {sources} выпускают через эту ноду.",
  "{v1} arrive from two nodes at once and are left to this node's own route.":
    "{v1} приходят сразу с двух нод и выходят по собственному маршруту этой ноды.",
  "default routing rules": "правила маршрутизации по умолчанию",
  "a more specific rule in this node's default wins these hosts: {toks}": "в правилах этой ноды по умолчанию есть более точное — эти адреса забирает оно: {toks}",
  "Node default (Settings ▸ Network ▸ Default exit):": "Как у ноды (Настройки ▸ Сеть ▸ Выход по умолчанию):",
  "everything else": "всё остальное",
  "a more specific rule below wins these hosts for the traffic it names: {toks}": "ниже есть более точное правило — для своего трафика эти адреса забирает оно: {toks}",
  "an exit": "выход",
  "default routing exit addresses": "адреса выхода для правил по умолчанию",
  // …and the panel's sentences for it
  "{node} needs an update to route traffic cascaded in by destination — until then it all leaves by {catch}.":
    "{node} нужно обновить для маршрутизации входящего трафика по направлениям — до обновления он весь выходит через {catch}.",
  "{v1} ({v2}) isn't sent to {v3}: {v4}, so replies couldn't find their way back. {v5}":
    "{v1} ({v2}) не отправляется на {v3}: {v4}, и ответы не смогли бы вернуться. {v5}",
  "{v1} there uses {v2}": "там {v1} использует {v2}",
  "{v1} on {v2} already sends it {v3}": "{v1} на {v2} уже отправляет туда {v3}",
  "Rules toward {v1} are skipped for {v2} until one of them gets a different subnet.":
    "Правила в сторону {v1} для {v2} пропускаются, пока одному из них не дадут другую подсеть.",
  "Forwarding is off for {v1}, so its traffic leaves by this server's own address until one of them gets a different subnet.":
    "Пересылка для {v1} выключена, и его трафик выходит с собственного адреса этого сервера, пока одному из них не дадут другую подсеть.",
  "traffic cascaded in": "трафик с других нод",
  "{v1} and traffic cascaded in": "{v1} и трафик с других нод",
  "this node's own address": "собственный адрес этой ноды",
  "A node's default rules apply to its own clients or to traffic cascaded in, not to chosen people":
    "Правила ноды по умолчанию действуют на её клиентов или на трафик с других нод, а не на выбранных людей",
  "a rule's audience must be local or cascaded": "аудитория правила должна быть local или cascaded",
  "“Everything else” applies to both this node's clients and traffic cascaded in":
    "«Всё остальное» действует и на клиентов этой ноды, и на трафик с других нод",

  // Text that was written straight into a template (1.8.8 qualification): the audits skip a lone lowercase word
  // and never read a template's own text, so these reached the Russian panel in English.
  "on {v1}": "на {v1}",
  "looks like {v1}": "похоже на {v1}",
  "Detected *{v1}* from its files": "Определено по его файлам: *{v1}*",
  // "[cascade] to msk-main" — the node an interface's traffic is carried to
  "fwd|to": "на",
  "Download .{v1}": "Скачать .{v1}",
  "e.g. {v1}": "например, {v1}",
  // a list's fleet switch: "on 2/3 ▾"
  "fleet|on": "на",
  "{v1}–{v2} of {v3}": "{v1}–{v2} из {v3}",
  "up {v1}": "работает {v1}",
  "Restore {v1}": "Восстановить {v1}",
  // the type chip of an interface still being taken over from the host
  "tag|load": "импорт",
  "sev|Critical": "критично",
  "sev|Warning": "предупреждение",
  "Default ON": "По умолчанию: вкл",
  "Default OFF": "По умолчанию: выкл",
  "No forks are enabled — the install picker will be empty.": "Ни один форк не включён — список установки будет пуст.",
  "updated {v1}": "обновлено {v1}",
  "Revoke *{v1}* from {v2}? Access is cut immediately and the key changes — re-adding later needs a fresh QR / config.":
    "Отозвать *{v1}* у пользователя {v2}? Доступ прекратится сразу, а ключ сменится — чтобы вернуть его позже, понадобится новый QR / конфиг.",
  "Revoke *{v1}* from the user? Access is cut immediately and the key changes — re-adding later needs a fresh QR / config.":
    "Отозвать *{v1}* у пользователя? Доступ прекратится сразу, а ключ сменится — чтобы вернуть его позже, понадобится новый QR / конфиг.",
  // the colour sample's name while the name field is still empty
  "tag|node": "нода",
  // a client-roster file with no newer commit upstream
  "file|current": "актуален",
  "WDTT-proxy": "WDTT-прокси",
  "csqtt-proxy": "csqtt-прокси",
  // the panel's built-in block categories (swg-panel-server BLOCK_CATEGORIES / MECH_CATEGORIES) — see blockCatLabel
  "bcat|Ads & Trackers": "Реклама и трекеры",
  "bcat|Malware, Phishing & C2": "Вредоносное ПО, фишинг, C2",
  "bcat|Adult": "Для взрослых",
  "bcat|Gambling": "Азартные игры",
  "bcat|Social media": "Соцсети",
  "bcat|Gaming": "Игры",
  "bcat|Tor exit nodes": "Выходные узлы Tor",
  "bcat|Malware / C2 IPs": "Вредоносные IP / C2",
  "bcat|Torrents / P2P": "Торренты / P2P",
  "bcat|SMTP :25 (outbound mail)": "SMTP :25 (исходящая почта)",
  "bcat|Port-scan / Brute-force": "Сканы портов / подбор паролей",
  "bcat|Cryptomining": "Криптомайнинг",
  // the lists behind them (swg-panel-server BLOCK_PROVIDER_LISTS) — see blistText: every description, and each NAME that
  // describes content; a provider's own edition or brand name (Pro, Light, Level 1, Spamhaus DROP…) has no line on purpose
  "blist|Abuse": "Злоупотребления",
  "blist|Ad servers": "Рекламные серверы",
  "blist|Ads": "Реклама",
  "blist|Adult": "Для взрослых",
  "blist|Cryptojacking": "Криптоджекинг",
  "blist|Cryptomining": "Криптомайнинг",
  "blist|DoH resolvers": "DoH-резолверы",
  "blist|Drugs": "Наркотики",
  "blist|Exit nodes": "Выходные узлы",
  "blist|Fake news": "Фейковые новости",
  "blist|Fraud": "Мошенничество",
  "blist|Gambling": "Азартные игры",
  "blist|Gaming": "Игры",
  "blist|Malware": "Вредоносное ПО",
  "blist|Phishing": "Фишинг",
  "blist|Porn": "Порно",
  "blist|Ransomware": "Вымогатели",
  "blist|Redirect / shorteners": "Редиректы / сокращатели",
  "blist|Scam": "Скам",
  "blist|Smart-TV telemetry": "Телеметрия смарт-ТВ",
  "blist|Social": "Соцсети",
  "blist|Social networks": "Соцсети",
  "blist|Tracking": "Трекинг",
  "blist|+ adult / pornography": "+ для взрослых / порнография",
  "blist|+ fake-news sites": "+ сайты фейковых новостей",
  "blist|+ gambling": "+ азартные игры",
  "blist|+ social media": "+ соцсети",
  "blist|Abuse & spam sources": "Источники злоупотреблений и спама",
  "blist|Active attackers (recent)": "Активные атакующие (недавние)",
  "blist|Ads + malware (the base list)": "Реклама + вредоносное ПО (базовый список)",
  "blist|Adult / pornographic domains": "Домены для взрослых / порнография",
  "blist|Adult / pornographic sites": "Сайты для взрослых / порнография",
  "blist|Advertising domains": "Рекламные домены",
  "blist|Aggressive — maximum coverage": "Агрессивный — максимальный охват",
  "blist|All-in-one: ads, malware, phishing & tracking — low false positives":
    "Всё в одном: реклама, вредоносное ПО, фишинг и трекинг — мало ложных срабатываний",
  "blist|Analytics & tracking domains": "Домены аналитики и трекинга",
  "blist|Balanced ads + tracking blocklist": "Сбалансированный список рекламы и трекинга",
  "blist|Balanced — fewest false positives": "Сбалансированный — меньше всего ложных срабатываний",
  "blist|Broader attack sources": "Более широкий круг источников атак",
  "blist|Crypto-mining & crypto-scam domains": "Домены криптомайнинга и криптомошенничества",
  "blist|Drug-related sites": "Сайты, связанные с наркотиками",
  "blist|Facebook / Meta domains": "Домены Facebook / Meta",
  "blist|Fraudulent sites": "Мошеннические сайты",
  "blist|Fresh phishing domains (non-commercial)": "Свежие фишинговые домены (некоммерческий)",
  "blist|Gambling & betting sites": "Азартные игры и ставки",
  "blist|Gambling sites": "Сайты азартных игр",
  "blist|Game platforms & services": "Игровые платформы и сервисы",
  "blist|Hand-curated ads + trackers": "Реклама и трекеры, отобранные вручную",
  "blist|High-confidence hostile IPs — safe default":
    "Надёжно подтверждённые враждебные IP — безопасный выбор по умолчанию",
  "blist|Hijacked / criminal netblocks": "Угнанные и преступные блоки адресов",
  "blist|In-browser crypto-mining": "Криптомайнинг в браузере",
  "blist|Known malware hosts": "Известные узлы вредоносного ПО",
  "blist|Lighter all-in-one — the essentials only": "Облегчённый «всё в одном» — только самое необходимое",
  "blist|Malware hosts": "Узлы вредоносного ПО",
  "blist|Malware, phishing & C2 domains": "Домены вредоносного ПО, фишинга и C2",
  "blist|Phishing sites": "Фишинговые сайты",
  "blist|Public DNS-over-HTTPS endpoints": "Публичные адреса DNS-over-HTTPS",
  "blist|Ransomware infrastructure": "Инфраструктура вымогателей",
  "blist|Scam sites": "Скам-сайты",
  "blist|Smaller ads list, fewer false positives": "Список рекламы поменьше, меньше ложных срабатываний",
  "blist|Smart-TV tracking & telemetry": "Трекинг и телеметрия смарт-ТВ",
  "blist|Social-media platforms": "Платформы соцсетей",
  "blist|TikTok domains": "Домены TikTok",
  "blist|Top attacking subnets (SANS)": "Самые активные атакующие подсети (SANS)",
  "blist|Tor network exit-node IPs": "IP выходных узлов сети Tor",
  "blist|URL shorteners & redirectors": "Сокращатели ссылок и редиректоры",
  "blist|YouTube domains": "Домены YouTube",
  "The check found this link no longer exists — it is no longer handed out. Check it again: if it works, it comes back.": "Проверка показала, что этой ссылки больше нет — она больше не выдаётся. Проверьте её снова: если она работает, вернётся в выдачу.",
  "No longer exists": "Ссылки больше нет",
  "Check whether this room still exists": "Проверить, есть ли ещё эта комната",
  "The link works — it is handed out again.": "Ссылка работает — она снова выдаётся.",
  "The link works. You marked it dead — mark it alive to hand it out again.": "Ссылка работает. Вы отметили её мёртвой — отметьте живой, чтобы снова выдавать.",
  "The link works.": "Ссылка работает.",
  "This link no longer exists.": "Этой ссылки больше нет.",
  "This link no longer exists — marked dead, moved {v1} to another link.": "Этой ссылки больше нет — отмечена мёртвой, на другую ссылку переведено: {v1}.",
  "This link no longer exists — marked dead.": "Этой ссылки больше нет — отмечена мёртвой.",
  "{v1} limited the check — nothing changed. Try again later.": "{v1} ограничил проверку — ничего не изменилось. Попробуйте позже.",
  "{v1} didn't answer — nothing changed.": "{v1} не ответил — ничего не изменилось.",
  "{v1} gave no clear answer — nothing changed.": "{v1} не дал ясного ответа — ничего не изменилось.",
  "Couldn't check": "Не удалось проверить",
  "Not checked yet": "Ещё не проверялись",
  "{v1} limited the check, next try in {v2}": "{v1} ограничил проверку, следующая попытка через {v2}",
  "{v1} limited the check": "{v1} ограничил проверку",
  "{v1} didn't answer, next try in {v2}": "{v1} не ответил, следующая попытка через {v2}",
  "{v1} didn't answer": "{v1} не ответил",
  "Checked {v1}": "Проверено {v1}",
  "Check every live VK Teams and Dion link every 6 hours, one at a time, from this panel's address. A guest enters a VK Teams call for about a second.": "Проверять каждую живую ссылку VK Teams и Dion раз в 6 часов, по одной, с адреса этой панели. В звонок VK Teams гость заходит примерно на секунду.",
  "Every 6 h": "Каждые 6 ч",
  "Checking {v1}.": "Проверяю: {v1}.",
  "A check is already running.": "Проверка уже идёт.",
  "No live links to check.": "Нет живых ссылок для проверки.",
  "Check every live VK Teams and Dion link now — dead ones are skipped; check a dead one on its own row": "Проверить сейчас каждую живую ссылку VK Teams и Dion — мёртвые пропускаются; мёртвую проверьте в её строке",
  "vk|Check all": "Проверить все",
  "vk|All": "Все",
  "Show links of": "Показать ссылки",
  "Check this link: a guest enters the call for about a second and leaves": "Проверить ссылку: гость зайдёт в звонок примерно на секунду и выйдет",
  "Works, checked {v1}": "Работает, проверено {v1}",
  "No longer exists, checked {v1}": "Ссылки больше нет, проверено {v1}",
  "No clear answer, checked {v1}": "Нет ясного ответа, проверено {v1}",
  "The check found this link no longer exists": "Проверка показала, что этой ссылки больше нет",
  "{v1} isn't a call link: a VK call, a VK Teams call or a Dion room.": "{v1} — не ссылка на звонок: нужен звонок VK, VK Teams или комната Dion.",
  "Not a call link — expected a VK call (https://vk.ru/call/join/…), a VK Teams call (https://calls.myteam.mail.ru/join/…) or a Dion room (https://dion.vc/event/…)": "Это не ссылка на звонок — нужна ссылка на звонок VK (https://vk.ru/call/join/…), VK Teams (https://calls.myteam.mail.ru/join/…) или комнату Dion (https://dion.vc/event/…)",
  "That link is no longer in the pool.": "Этой ссылки уже нет в пуле.",
  "Create link": "Создать ссылку",
  "Link created.": "Ссылка создана.",
  "Couldn't create the link": "Не удалось создать ссылку",
  "made by the panel, no account needed": "создаст панель, аккаунт не нужен",
  "made by the csqtt server “{v1}”": "создаст csqtt-сервер «{v1}»",
  "made by the csqtt server “{v1}” with its own VK account": "создаст csqtt-сервер «{v1}» своим аккаунтом VK",
  "needs a csqtt 2.6.1 server with a VK account": "нужен csqtt-сервер 2.6.1 с аккаунтом VK",
  "VK may restrict an account that creates calls: better a separate one, not your own.": "VK может ограничить аккаунт, который создаёт звонки: лучше отдельный, не личный.",
  "csqtt server “{v1}” is already making a link": "csqtt-сервер «{v1}» уже создаёт ссылку",
  "Waiting for a link from the server “{v1}”…": "Ждём ссылку от сервера «{v1}»…",
  "The link is not created: VK did not accept the account of the server “{v1}”. Give it another one.": "Ссылка не создана: VK не принял аккаунт сервера «{v1}». Задайте ему другой.",
  "The link is not created: VK asks to confirm the account of the server “{v1}”. Sign in to that account in a browser, confirm it and try again.": "Ссылка не создана: VK просит подтвердить аккаунт сервера «{v1}». Войдите в этот аккаунт в браузере, подтвердите его и попробуйте ещё раз.",
  "The link is not created: VK did not answer the server “{v1}”. Try again.": "Ссылка не создана: VK не ответил серверу «{v1}». Попробуйте ещё раз.",
  "The link is not created: VK asks to wait. Try again in a few minutes.": "Ссылка не создана: VK просит подождать. Попробуйте через несколько минут.",
  "The link is not created: the server “{v1}” restarted. Try again.": "Ссылка не создана: сервер «{v1}» перезапустился. Попробуйте ещё раз.",
  "The link is not created: the server “{v1}” cannot write to its disk.": "Ссылка не создана: сервер «{v1}» не может записать данные на диск.",
  "The server “{v1}” did not answer. If the link is created, it appears here.": "Сервер «{v1}» не ответил. Если ссылка создана, она появится здесь.",
  "The link is not created: VK refused. Try again later.": "Ссылка не создана: VK отказал. Попробуйте позже.",
  "This server cannot make a VK link now.": "Этот сервер сейчас не может создать ссылку VK.",
  "This server is already making a link.": "Этот сервер уже создаёт ссылку.",
  "needs a csqtt 2.6.1 server with a Dion account": "нужен csqtt-сервер 2.6.1 с аккаунтом Dion",
  "csqtt server “{v1}” is offline": "csqtt-сервер «{v1}» не в сети",
  "csqtt server “{v1}” is already making a room": "csqtt-сервер «{v1}» уже создаёт комнату",
  "update the node “{v1}” first": "сначала обновите ноду «{v1}»",
  "Waiting for a room from the server “{v1}”…": "Ждём комнату от сервера «{v1}»…",
  "The room is not created: Dion did not answer the server “{v1}”. Try again.": "Комната не создана: Dion не ответил серверу «{v1}». Попробуйте ещё раз.",
  "The room is not created: Dion asks to wait. Try again in a minute.": "Комната не создана: Dion просит подождать. Попробуйте через минуту.",
  "The room is not created: the Dion sign-in has ended. Give the server “{v1}” its Dion account again.": "Комната не создана: вход в Dion закончился. Задайте аккаунт Dion сервера «{v1}» заново.",
  "The room is not created: the server “{v1}” restarted. Try again.": "Комната не создана: сервер «{v1}» перезапустился. Попробуйте ещё раз.",
  "The room is not created: the server “{v1}” cannot write to its disk.": "Комната не создана: сервер «{v1}» не может записать данные на диск.",
  "The server “{v1}” did not answer. If the room is created, it appears here.": "Сервер «{v1}» не ответил. Если комната создана, она появится здесь.",
  "The room is not created: Dion refused. Try again later.": "Комната не создана: Dion отказал. Попробуйте позже.",
  "This user already has {v1} links of this kind.": "У этого пользователя уже есть {v1} ссылок этого вида.",
  "VK Teams did not answer. Try again.": "VK Teams не ответил. Попробуйте ещё раз.",
  "VK asks to wait. Try again in a few minutes.": "VK просит подождать. Попробуйте через несколько минут.",
  "VK Teams did not give a link. Try again later.": "VK Teams не дал ссылку. Попробуйте позже.",
  "This server cannot make a Dion room now.": "Этот сервер сейчас не может создать комнату Dion.",
  "This server is already making a room.": "Этот сервер уже создаёт комнату.",
  "Call link check marked links dead": "Проверка ссылок на звонки отметила ссылки мёртвыми",
  "Turned the call link check on": "Включена проверка ссылок на звонки",
  "Turned the call link check off": "Выключена проверка ссылок на звонки",
  // the next one and the two «VK link check» below stay for the log of 1.8.11–1.8.13
  "VK check marked links dead": "Проверка VK отметила ссылки мёртвыми",
  "{links}, reassigned {count}": "{links}, переназначено: {count}",
  "Turned the VK link check on": "Включена проверка VK-ссылок",
  "Turned the VK link check off": "Выключена проверка VK-ссылок",
  "Sort by the last check": "Сортировать по последней проверке",
  "This page is out of date — reload it, then redo your change.": "Страница устарела — перезагрузите её и повторите изменение.",
  "This user's links changed while the sheet was open — check them and save again.": "Ссылки пользователя изменились, пока окно было открыто — проверьте их и сохраните снова.",
  "{v1} called most links dead — none was marked. Check one on its row to be sure.": "{v1} назвал мёртвыми большинство ссылок — ни одна не отмечена. Проверьте одну в её строке, чтобы убедиться.",

  // ── the phone UI (docs/MOBILE-PLAN.md) ──
  "More": "Ещё",
  "Settings": "Настройки",
  "Desktop view": "Версия для компьютера",
  "Mobile view": "Версия для телефона",
  "theme|Auto": "Авто",
  "theme|Light": "Светлая",
  "theme|Dark": "Тёмная",
  "This app opens the old address for good: open the new one in the browser and install the app from there again.": "Это приложение всегда открывает старый адрес: откройте новый в браузере и установите приложение оттуда заново.",
  "Filters": "Фильтры",
  "rowact|Device": "Устройство",   // its swipe cell is 80 px (m.css .iconbtn-add): in 62 px the word was cut (operator, 2026-10-29)
  "Check": "Проверить",
  "What this switch does": "Что делает этот переключатель",
  "Fix": "Исправить",
  "App routing: {v1} has www. twice — drop one": "Маршрутизация приложений: в {v1} дважды www. — уберите один",
  "Online now · {n}": "Сейчас онлайн · {n}",
  "Open Live": "Открыть «Онлайн»",
  "Dismissed": "Скрытое",
  "Up to date": "Актуален",
  "Open node": "Открыть ноду",
  "Add an exit": "Добавить выход",
  "rowact|Restart": "Рестарт",
  "rowact|New": "Новый",
  "Stop + remove this interface and the devices' connections on it":
    "Остановить и удалить этот интерфейс вместе с подключениями устройств на нём",
  "rowact|Stop": "Стоп",
  "rowact|Start": "Старт",
  "csqtt version": "Версия csqtt",
  "The apps {v1} servers hand out. Where you haven't chosen, {v1} gets 2.1's app if it speaks {v1}, else the first that does — shown below.": "Приложения, которые выдают серверы {v1}. Где выбора нет, {v1} получает приложение 2.1, если оно умеет {v1}, иначе первое, которое умеет, — оно показано ниже.",
  "The apps MRTT servers hand out. Where you haven't chosen, the first below that speaks MRTT; csqtt's own choices never apply to it.": "Приложения, которые выдают серверы MRTT. Где выбора нет — первое из списка ниже, которое умеет MRTT; выбор для csqtt к нему не применяется.",
  "The apps 2.1 servers hand out — and {v1} servers too, where you haven't chosen for {v1} and the app speaks it.": "Приложения, которые выдают серверы 2.1, — и серверы {v1} тоже, где для {v1} ничего не выбрано, а приложение умеет {v1}.",
  "A free Cloudflare account, registered for this node": "Бесплатный аккаунт Cloudflare, зарегистрированный для этой ноды",
  "A WireGuard or AmneziaWG profile from anywhere else": "Профиль WireGuard или AmneziaWG откуда угодно",
  "An upstream that connects to this node, such as a router behind NAT": "Внешний выход, который сам подключается к этой ноде, — например роутер за NAT",
  "A SOCKS5 proxy's address and login": "Адрес и логин SOCKS5-прокси",
  "New interface": "Новый интерфейс",
  "New proxy": "Новый прокси",
  "These interfaces' live logs": "Логи этих интерфейсов онлайн",
  "Nothing else needs attention — what you set aside is at the bottom.": "Больше ничего не требует внимания — скрытое внизу страницы.",
  "Users or devices": "Пользователи или устройства",
  "Sort by": "Сортировка",
  "Ascending": "По возрастанию",
  "Descending": "По убыванию",

  // ── speed limits (docs/LIMITS-PLAN.md, limits-l3) ──
  // «Загрузка / отдача» from the DEVICE's side, as the limit is set. {node} is a node's own name: «на {node}» only. {src} is the
  // short source (lim|…) in the genitive, so it reads after a figure: «↓ 20 Мбит/с · группы Семья».
  "Speed limit": "Ограничение скорости",
  "col|Speed limit": "Ограничение",
  "No limit": "Без ограничения",
  "no limit": "без лимита",   // a placeholder in a ~116 px box: «без ограничения» is cut
  "Download / upload": "Загрузка / отдача",
  "Combined": "Общее",
  "lim|Download": "Загрузка",
  "lim|Upload": "Отдача",
  "Both ways together": "Оба направления вместе",
  "Mbit/s": "Мбит/с",
  "{v1} Mbit/s both ways": "{v1} Мбит/с на оба направления",
  "download {v1}": "загрузка {v1}",
  "upload {v1}": "отдача {v1}",
  "lim|own": "своё",
  "lim|device": "устройства",
  "lim|user {name}": "пользователя {name}",
  "lim|group {name}": "группы {name}",
  "This replaces the device's limit ({lim}).": "Заменяет ограничение устройства ({lim}).",
  "Without one of its own, the device's limit applies: {lim}.": "Без собственного действует ограничение устройства: {lim}.",
  "This replaces {name}'s limit ({lim}).": "Заменяет ограничение пользователя {name} ({lim}).",
  "Without one of its own, {name}'s limit applies: {lim}.": "Без собственного действует ограничение пользователя {name}: {lim}.",
  "This replaces group {name}'s limit ({lim}).": "Заменяет ограничение группы {name} ({lim}).",
  "Without one of its own, group {name}'s limit applies: {lim}.": "Без собственного действует ограничение группы {name}: {lim}.",
  "Held at its speed limit: {lim} ({src})": "Упирается в ограничение скорости: {lim} ({src})",
  "Not enforced on {node}: it runs a version without speed limits. Update it.": "Не действует на {node}: там версия без ограничений скорости. Обновите ноду.",
  "Not enforced on {nodes}: they run a version without speed limits. Update them.": "Не действует на {nodes}: там версия без ограничений скорости. Обновите эти ноды.",
  "Not enforced for {targets}: this server build can't prove which address a device has.": "Не действует для {targets}: эта сборка сервера не может подтвердить, какой адрес у устройства.",
  "speed limit not applied on {v1}: {v2} — nothing is cut, traffic there runs unlimited": "ограничение скорости не применено на {v1}: {v2} — никто не отключён, трафик там идёт без ограничения",
  "speed limits: sharing a limit between its devices failed ({v1}) — every limit still holds, the shares may be uneven": "ограничения скорости: не удалось поделить ограничение между устройствами ({v1}) — каждое ограничение соблюдается, но доли могут быть неравными",
  "speed limits: the panel's last list was refused ({v1}) — the limits loaded before stay": "ограничения скорости: последний список от панели отклонён ({v1}) — действуют загруженные раньше",
  "speed limits: the node's limiter failed ({v1}) — its changes may not all be in force; nothing is cut": "ограничения скорости: сбой ограничителя на ноде ({v1}) — изменения могли примениться не полностью; никто не отключён",
  "firewalld {v1} on this server is too old for swgPanel to let devices through — they may have no internet until it is 0.9 or newer":
    "firewalld {v1} на этом сервере слишком старый, swgPanel не может пропустить через него устройства — у них может не быть интернета, пока не установлен 0.9 или новее",
  "firewalld on this server may leave devices without internet, and this container can't reach it — set TURN_MANAGE=panel by running the Docker installer again":
    "firewalld на этом сервере может оставить устройства без интернета, а из контейнера до него не достучаться — запустите установщик Docker ещё раз и задайте TURN_MANAGE=panel",
  "firewalld may leave devices without internet: swgPanel's rule is saved, but loading it now would drop rules that are not ({v1}). Save them, or restart the server":
    "firewalld может оставить устройства без интернета: правило swgPanel сохранено, но если загрузить его сейчас, пропадут несохранённые правила ({v1}). Сохраните их или перезагрузите сервер",
  "firewalld may leave devices without internet: it did not take swgPanel's rule ({v1})":
    "firewalld может оставить устройства без интернета: он не принял правило swgPanel ({v1})",
  "speed limits are not loaded yet ({v1}) — nothing is cut, traffic runs unlimited until they are": "ограничения скорости ещё не загружены ({v1}) — никто не отключён, трафик идёт без ограничения, пока их нет",
  "Enter a download or an upload limit, or choose No limit.": "Укажите ограничение на загрузку или отдачу либо выберите «Без ограничения».",
  "One budget for all of this person's devices on a server, shared between the ones in use. On two servers they can reach it on each.":
    "Один бюджет на все устройства человека на сервере, общий для тех, что сейчас в работе. На двух серверах он может использовать его полностью на каждом.",
  "One budget for everyone in the group on a server, shared between the devices in use. On two servers the group can reach it on each. A person in two limited groups gets the lower limit, and a person's own limit replaces the group's.":
    "Один бюджет на всю группу на сервере, общий для устройств, что сейчас в работе. На двух серверах группа может использовать его полностью на каждом. Человек в двух группах с ограничением получает меньшее, а собственное ограничение человека заменяет групповое.",
  "For this device on each server it is on. Download and upload are the device's own.": "Для этого устройства на каждом его сервере. Загрузка и отдача — со стороны устройства.",
  "For this connection only. Removing the connection removes its limit too.":
    "Только для этого подключения. Удалите подключение — уйдёт и его ограничение.",
  "Speed limit for this connection": "Ограничение скорости этого подключения",
  "Speed limit for this connection: {lim}": "Ограничение скорости этого подключения: {lim}",
  "Speed limit — {v1} on {v2}": "Ограничение скорости — {v1} на {v2}",
  "The gauge sets that connection's own speed limit.": "Значок спидометра задаёт собственное ограничение скорости подключения.",
  "This connection's own speed limit: {lim}": "Собственное ограничение скорости подключения: {lim}",
  "Saving removes this connection and its own speed limit ({lim}).":
    "При сохранении подключение удалится вместе со своим ограничением скорости ({lim}).",
  "Removing {target} removes its own speed limit. Added again, it starts without one.":
    "Вместе с {target} удалится и его собственное ограничение скорости. При повторном подключении его не будет.",
  "Removing {targets} removes their own speed limits. Added again, they start without one.":
    "Вместе с {targets} удалятся и их собственные ограничения скорости. При повторном подключении их не будет.",
  "not enforced here": "здесь не действует",
  "not enforced over RAW": "не действует через RAW",
  "Write a limit without a thousands separator: 1000, or 1.5 for a fraction.": "Пишите без разделителя тысяч: 1000, а дробное — 1,5.",
  "A limit wasn't saved.": "Ограничение не сохранено.",
  // ── volume limits (docs/LIMITS-PLAN.md §3.5, limits-l4) ── «объём» is the limit, «трафик» what is used. GB = ГБ (10^9 bytes).
  "Volume limit": "Лимит трафика",
  "GB": "ГБ",
  "{v1} GB": "{v1} ГБ",
  "vol|Period": "Период",
  "At the limit": "При исчерпании",
  "vol|Day": "День",
  "vol|Week": "Неделя",
  "vol|Month": "Месяц",
  "vol|Total": "Всего",
  "vol|today": "сегодня",
  "vol|this week": "за неделю",
  "vol|since the renewal on {v1}": "с продления {v1}",
  "vol|this month": "за месяц",
  "vol|in total": "всего",
  "Cut off": "Отключить",
  "Slow to 1 Mbit/s": "Снизить до 1 Мбит/с",
  "Total never resets.": "«Всего» не сбрасывается.",
  "A week starts on Monday; days follow the panel's time zone.": "Неделя начинается с понедельника; дни считаются в часовом поясе панели.",
  "Counts all of this person's devices together, on every server.": "Считаются все устройства человека вместе, на всех серверах.",
  "One budget for everyone in the group together, on every server. A person's own limit and their devices' count too: whichever runs out first applies.":
    "Один лимит на всю группу вместе, на всех серверах. Лимиты самого человека и его устройств тоже действуют: срабатывает тот, что исчерпан первым.",
  "This device on every server together. Its person's and group's limits count too.": "Это устройство на всех серверах вместе. Лимиты его владельца и группы тоже действуют.",
  "Used {when}: {used}.": "Использовано {when}: {used}.",
  "Cut off now.": "Сейчас отключено.",
  "Slowed to 1 Mbit/s now.": "Сейчас скорость снижена до 1 Мбит/с.",
  "Resets {v1}.": "Сброс {v1}.",
  "The traffic history is off on this panel, so no volume limit is enforced.": "История трафика на этой панели выключена, поэтому лимиты трафика не действуют.",
  "volume used up": "лимит трафика исчерпан",
  "Cut off: the volume limit is used up": "Отключено: лимит трафика исчерпан",
  "{v1} together": "{v1} вместе",
  "lim|its owner": "владельца",
  "Slowed to 1 Mbit/s now: {name} has used up a volume limit": "Сейчас скорость снижена до 1 Мбит/с: у {name} исчерпан лимит трафика",
  "Slowed to 1 Mbit/s now: a volume limit is used up": "Сейчас скорость снижена до 1 Мбит/с: лимит трафика исчерпан",
  "Cut off now: {name} has used up a volume limit": "Сейчас отключено: у {name} исчерпан лимит трафика",
  "Cut off now: {name}'s subscription has ended": "Сейчас отключено: у {name} закончилась подписка",
  "Cut off now: a volume limit is used up": "Сейчас отключено: лимит трафика исчерпан",
  "Cut off now: its access date has passed": "Сейчас отключено: срок доступа прошёл",
  "Access date, speed limit and volume limit": "Срок доступа, ограничение скорости и лимит трафика",
  "Limits saved.": "Ограничения сохранены.",
  "Limits": "Ограничения",
  "its volume limit is used up": "его лимит трафика исчерпан",
  "A volume limit is download and/or upload, or one combined figure, with a period": "Лимит трафика — это загрузка и/или отдача либо одно общее значение, с периодом",
  "A volume limit must be between {v1} and {v2} GB": "Лимит трафика должен быть от {v1} до {v2} ГБ",
  "kind (user, group or peer) and id are required": "Нужны kind (user, group или peer) и id",
  "Volume limit reached — cut off": "Лимит трафика исчерпан — отключено",
  "Volume limit reached — slowed": "Лимит трафика исчерпан — скорость снижена",
  "Volume limit lifted": "Лимит трафика снова доступен",
  "Changed group volume limit": "Изменён лимит трафика группы",
  "Changed device volume limit": "Изменён лимит трафика устройства",
  // csqtt 2.6: the two protections and «Calls» (js/csqtt-guard.js; card csqtt-26). `one|` = the singular verb (1, 21 …).
  "Scanner protection": "Защита от сканеров",
  // csqtt-leftovers-1814: the take-over of a 2.6 server, the apps of a protected one, a server type switched off in Settings
  "The server's VK account doesn't come across. After the take-over, give it again in the server's settings.":
    "Аккаунт VK сервера не переносится. После приёма передайте его заново в настройках сервера.",
  "The server's Dion account doesn't come across. After the take-over, give it again in the server's settings.":
    "Аккаунт Dion сервера не переносится. После приёма передайте его заново в настройках сервера.",
  "The server's VK and Dion accounts don't come across. After the take-over, give both again in the server's settings.":
    "Аккаунты VK и Dion сервера не переносятся. После приёма передайте оба заново в настройках сервера.",
  "A server with both protections on skips a chosen app it doesn't answer.":
    "Сервер, где включены обе защиты, пропускает выбранное приложение, если не отвечает ему.",
  "{v1} is switched off in {link}. Switch on one of its servers there to create it here.":
    "{v1} выключен в разделе {link}. Включите там один из его серверов, чтобы создавать его здесь.",
  // one window per csqtt server (js/group-sheet.js, turn.js CsqttServerSheet)
  "Who can connect": "Кто может подключиться",
  "In people's apps": "В приложениях людей",
  "Advanced": "Дополнительно",
  "{v1}, port {v2}": "{v1}, порт {v2}",
  "{v1} per link": "{v1} на ссылку",
  "Protection on": "Защита включена",
  "Protection in part": "Защита частично",
  "Protection off": "Защита выключена",
  "Out through this server": "Выход через этот сервер",
  "Out through {v1}": "Выход через {v1}",
  "Out by routing rules": "Выход по правилам",
  "Out by the node's default rules": "Выход по правилам этой ноды по умолчанию",
  "Way out not chosen": "Выход не выбран",
  "All apps through the VPN": "Все приложения через VPN",
  "Nothing changed": "Ничего не изменено",
  "Only chosen apps through the VPN": "Через VPN только выбранные приложения",
  "All but chosen apps through the VPN": "Через VPN все, кроме выбранных приложений",
  "A rule for sites or addresses": "Правило для сайтов или адресов",
  "Added to the server's start command as they are.": "Добавляются к команде запуска сервера как есть.",
  "extra flags": "свои флаги",
  "NAT address": "адрес NAT",
  "How phones and computers get into the call that carries the VPN.": "Как телефоны и компьютеры попадают в звонок, через который идёт VPN.",
  "Which apps the server answers, and how many devices one link serves.": "Каким приложениям сервер отвечает и сколько устройств работает по одной ссылке.",
  "Where people's traffic leaves, and what it may reach.": "Откуда трафик людей выходит в интернет и куда ему можно.",
  "What the server tells people's apps when they connect.": "Что сервер сообщает приложениям людей при подключении.",
  "Another address or port restarts the server and re-issues every device's link.": "Другой адрес или порт перезапустит сервер и перевыпустит ссылки всех устройств.",
  "The version switch needs a look": "Проверьте переход на другую версию",
  "Not saved yet": "Ещё не сохранено",
  "What you changed in this window is not saved.": "Изменения в этом окне не сохранены.",
  "People can change this in their app": "Люди могут менять это в своём приложении",
  "People choose": "Люди выбирают сами",
  "Fixed in people's apps": "Закреплено в приложениях людей",
  "Only apps that pass the check": "Только приложения с проверкой",
  "No WRAP connections": "Без WRAP",
  "DTLS check: over DTLS the server answers only apps with the check. Scanners and old apps get no answer.": "Проверка по DTLS: по DTLS сервер ответит только приложениям с проверкой. Сканеры и старые приложения не получат ответа.",
  "DTLS check: scanner protection will be on, old apps won't connect over DTLS.": "Проверка по DTLS: защита от сканеров будет включена, старые приложения не подключатся по DTLS.",
  "DTLS only: the server won't take WRAP-SRTP connections. Old apps and profiles where it is chosen connect over WRAP.": "Только DTLS: подключения по WRAP-SRTP сервер не примет. По WRAP подключаются старые приложения и профили, где он выбран.",
  "DTLS only: WRAP will be off, only DTLS connects.": "Только DTLS: WRAP будет выключен, подключиться можно только по DTLS.",
  "Turn on «Only apps that pass the check»?": "Включить «Только приложения с проверкой»?",
  "{v1} can't connect over DTLS": "{v1} не подключаются по DTLS",
  "one|{v1} can't connect over DTLS": "{v1} не подключается по DTLS",
  "{v1} won't be able to connect over DTLS": "{v1} не смогут подключиться по DTLS",
  "one|{v1} won't be able to connect over DTLS": "{v1} не сможет подключиться по DTLS",
  "Unknown addresses refused: {v1}": "Неизвестных отклонено: {v1}",
  "No old apps": "Старых приложений нет",
  "{v1} can't connect over WRAP": "{v1} не подключаются по WRAP",
  "one|{v1} can't connect over WRAP": "{v1} не подключается по WRAP",
  "WRAP works: used by {v1}": "WRAP работает: по нему подключаются {v1}",
  "one|WRAP works: used by {v1}": "WRAP работает: по нему подключается {v1}",
  "Nobody connected over WRAP": "По WRAP никто не подключался",
  "WRAP works; nobody connected over it": "WRAP работает, по нему никто не подключался",
  "Applying on the node…": "Применяется на ноде…",
  "Who exactly": "Кто именно",
  "Who can't connect over DTLS": "Кто не подключается по DTLS",
  "Who won't be able to connect over DTLS": "Кто не сможет подключиться по DTLS",
  "Who can't connect over WRAP": "Кто не подключается по WRAP",
  "Who connects over WRAP": "Кто подключается по WRAP",
  "Devices in the last 7 days": "Устройства за последние 7 дней",
  "Old app. Needs an update.": "Старое приложение. Нужно обновить.",
  "Phone clock is off. Turn on automatic time.": "Часы на телефоне сбиты. Нужно включить автоматическое время.",
  "Connects over WRAP. Choose DTLS-SRTP in the profile.": "Подключается по WRAP. Выбрать DTLS-SRTP в профиле.",
  "Old app, connects over WRAP. Needs an update.": "Старое приложение, подключается по WRAP. Нужно обновить.",
  "Unknown addresses: {v1}": "Неизвестные адреса: {v1}",
  "Since the server started. Protection didn't answer them: scanners or old apps.": "С запуска сервера. Защита им не ответила: это сканеры или старые приложения.",
  "Since the server started. They named no device — most likely scanners.": "С запуска сервера. Не назвали ни одного устройства — скорее всего, сканеры.",
  "Counting since {v1} — under 7 days.": "Счёт идёт с {v1} — меньше 7 дней.",
  "Turn WRAP off?": "Выключить WRAP?",
  "Turn on and save": "Включить и сохранить",
  "Turn WRAP off and save": "Выключить WRAP и сохранить",
  "{v1} connected in the last 7 days with an old app or a phone clock that is off. With the check they won't connect over DTLS until that is fixed.": "{v1} подключались за последние 7 дней старым приложением или со сбитыми часами. С проверкой они не подключатся по DTLS, пока это не исправят.",
  "one|{v1} connected in the last 7 days with an old app or a phone clock that is off. With the check they won't connect over DTLS until that is fixed.": "{v1} подключалось за последние 7 дней старым приложением или со сбитыми часами. С проверкой оно не подключится по DTLS, пока это не исправят.",
  "{v1} connected over WRAP in the last 7 days. Without WRAP they won't connect until DTLS-SRTP is chosen in the profile or the app is updated.": "{v1} подключались по WRAP за последние 7 дней. Без WRAP они не подключатся, пока в профиле не выберут DTLS-SRTP или не обновят приложение.",
  "one|{v1} connected over WRAP in the last 7 days. Without WRAP they won't connect until DTLS-SRTP is chosen in the profile or the app is updated.": "{v1} подключалось по WRAP за последние 7 дней. Без WRAP оно не подключится, пока в профиле не выберут DTLS-SRTP или не обновят приложение.",
  "Counting started only on {v1}: devices that haven't connected since are not on the list. Devices with an old app won't connect over DTLS until it is updated.": "Счёт идёт только с {v1}: кто не подключался с тех пор, в списке нет. Устройства со старым приложением не подключатся по DTLS, пока его не обновят.",
  "Counting started only on {v1}: devices that haven't connected since are not on the list. Devices that connect over WRAP won't connect until DTLS-SRTP is chosen in the profile or the app is updated.": "Счёт идёт только с {v1}: кто не подключался с тех пор, в списке нет. Устройства, которые подключаются по WRAP, не подключатся, пока в профиле не выберут DTLS-SRTP или не обновят приложение.",
  "The server hasn't counted devices yet, so none are on the list. Devices with an old app won't connect over DTLS until it is updated.": "Сервер ещё не считал устройства, поэтому в списке никого нет. Устройства со старым приложением не подключатся по DTLS, пока его не обновят.",
  "The server hasn't counted devices yet, so none are on the list. Devices that connect over WRAP won't connect until DTLS-SRTP is chosen in the profile or the app is updated.": "Сервер ещё не считал устройства, поэтому в списке никого нет. Устройства, которые подключаются по WRAP, не подключатся, пока в профиле не выберут DTLS-SRTP или не обновят приложение.",
  "Over WRAP they connect while it works.": "По WRAP подключатся, пока он работает.",
  "Connected devices stay until they reconnect.": "Уже подключённые останутся до переподключения.",
  // …and the panel's answers to a save (swg-panel-server /api/csqtt/set, /api/csqtt/version)
  "{v1} must be true or false": "{v1} должно быть true или false",
  "vk_calls must be own, hashes or server": "vk_calls должно быть own, hashes или server",
  "Phones that connected to csqtt 2.6 can't use 2.5 again until their link is imported by hand — this server stays on 2.6": "Телефоны, которые подключались к csqtt 2.6, не смогут вернуться на 2.5, пока их ссылку не импортируют вручную, — этот сервер остаётся на 2.6",
  "guard|on": "вкл",
  "guard|off": "выкл",
  "guard|partly": "частично",
  "{v1} can't connect": "{v1} не подключаются",
  "one|{v1} can't connect": "{v1} не подключается",
  "Calls": "Звонки",
  "How devices join the call": "Как устройства входят в звонок",
  "Own call": "Свой звонок",
  "By links": "По ссылкам",
  "From the server": "С сервера",
  "Each device starts its own call, as a VK Teams guest, with no account. This is how it works today.": "Каждое устройство само начинает звонок — гостем VK Teams, без аккаунта. Так работает сейчас.",
  "The server keeps two VK Teams links and devices join them. The users' call links go into the connections too.": "Сервер держит две ссылки VK Teams, устройства входят в них. Ссылки на звонки пользователей тоже идут в подключения.",
  "The server itself hands devices their way into the call. If VK Teams lets no guests in, a device makes its own call.": "Сервер сам раздаёт устройствам вход в звонок. Если VK Teams не пускает гостей, устройство звонит само.",
  "Backup way through DNS": "Запасной путь через DNS",
  "If a network keeps the app from the server, the app asks for the call through that network's DNS. Whoever runs that DNS then sees the server's address.": "Если сеть не пускает приложение к серверу, оно попросит звонок через DNS этой сети. Адрес сервера при этом виден тем, кто ведёт этот DNS.",
  "Works, checked {v1}": "Работает, проверено {v1}",
  "Requests do not arrive: open port 53 (UDP) at the hosting provider": "Запросы не доходят: откройте порт 53 (UDP) у хостера",
  "Requests do not arrive: publish port 53 of the container (\"<server address>:53:53/udp\") and open it at the hosting provider": "Запросы не доходят: опубликуйте порт 53 контейнера (\"<адрес сервера>:53:53/udp\") и откройте его у хостера",
  "The sslip.io service does not answer now": "Служба sslip.io сейчас не отвечает",
  "Could not check: the server gets no DNS answers": "Не удалось проверить: сервер не получает ответов DNS",
  "An IPv4 address is needed": "Нужен адрес IPv4",
  "Another csqtt server on this node, one swgPanel does not manage, takes these requests": "Эти запросы забирает другой сервер csqtt на этой ноде, которым swgPanel не управляет",
  "csqtt does not answer on this node: look at its log": "csqtt на этой ноде не отвечает: посмотрите его журнал",
  "The node could not set it up: {v1}": "Нода не смогла это настроить: {v1}",
  "csqtt's calls through DNS": "звонки csqtt через DNS",
  "unknown csqtt server": "неизвестный сервер csqtt",
  // csqtt 2.6.1: what the owner decides for a server's devices (js/csqtt-owner.js; card csqtt-limits). `one|` as above.
  "from csqtt 2.6.1": "с csqtt 2.6.1",
  "connections: {v1}": "подключений: {v1}",
  "Connections at once": "Подключений одновременно",
  "For every device without a number of its own or its group's: how many phones or computers may use its link at the same time. From 1 to 100; before csqtt 2.6.1 it was always 1.":
    "Для всех устройств, у которых нет своего числа или числа группы: сколько телефонов и компьютеров могут одновременно пользоваться одной ссылкой. От 1 до 100; до csqtt 2.6.1 было всегда 1.",
  "Connections at once: a whole number from 1 to 100, or empty": "Подключений одновременно: целое число от 1 до 100 или пусто",
  "Streams: a whole number from 3 to 100, or empty": "Потоки: целое число от 3 до 100 или пусто",
  "Only new apps": "Только новые приложения",
  "The server takes only apps that keep to the limits, the required rules and what you fix in people's apps. Old apps won't connect.":
    "Сервер примет только приложения, которые соблюдают лимиты, обязательные правила и то, что вы закрепили в приложениях людей. Старые приложения не подключатся.",
  "{v1} connected with an old app this week": "{v1} за неделю подключались старым приложением",
  "one|{v1} connected with an old app this week": "{v1} за неделю подключалось старым приложением",
  "{v1} tried to connect with an old app this week": "{v1} за неделю пробовали подключиться старым приложением",
  "one|{v1} tried to connect with an old app this week": "{v1} за неделю пробовало подключиться старым приложением",
  "Bind to device": "Привязка к устройству",
  "A link works only on the devices that turned it on first, as many as it may have connections at once. To move to another one, unbind the old one in the device's window.":
    "Ссылка работает только на тех телефонах и компьютерах, где её включили первыми. Мест столько, сколько подключений одновременно. Чтобы перейти на другой, отвяжите старый в окне устройства.",
  "{v1} connected this week with an app that can't be bound": "{v1} за неделю подключались приложением, которое нельзя привязать",
  "one|{v1} connected this week with an app that can't be bound": "{v1} за неделю подключалось приложением, которое нельзя привязать",
  "{v1} tried to connect this week with an app that can't be bound": "{v1} за неделю пробовали подключиться приложением, которое нельзя привязать",
  "one|{v1} tried to connect this week with an app that can't be bound": "{v1} за неделю пробовало подключиться приложением, которое нельзя привязать",
  "Turn off binding?": "Выключить привязку?",
  "Turn off and save": "Выключить и сохранить",
  "The server forgets every binding: the links work on any device. Turned on again, the places go to those who connect first.":
    "Сервер забудет все привязки: ссылки заработают на любых устройствах. Если включить её снова, места займут те, кто подключится первым.",
  "Apps that can't be bound": "Приложения, которые нельзя привязать",
  "Old apps": "Старые приложения",
  "Counting started only on {v1}: devices that haven't connected since are not on the list.": "Подсчёт начался только {v1}: устройств, которые с тех пор не подключались, в списке нет.",
  "The server hasn't counted devices yet, so none are on the list.": "Сервер ещё не считал устройства, поэтому список пуст.",
  "{v1} connected in the last 7 days with an app that can't be bound: they won't connect until it is updated.": "{v1} подключались за последние 7 дней приложением, которое нельзя привязать: они не подключатся, пока приложение не обновят.",
  "one|{v1} connected in the last 7 days with an app that can't be bound: they won't connect until it is updated.": "{v1} подключалось за последние 7 дней приложением, которое нельзя привязать: оно не подключится, пока приложение не обновят.",
  "{v1} connected in the last 7 days with an old app: they won't connect until it is updated.": "{v1} подключались за последние 7 дней старым приложением: они не подключатся, пока приложение не обновят.",
  "one|{v1} connected in the last 7 days with an old app: they won't connect until it is updated.": "{v1} подключалось за последние 7 дней старым приложением: оно не подключится, пока приложение не обновят.",
  "Turn on binding?": "Включить привязку?",
  "Take only new apps?": "Пускать только новые приложения?",
  "Each link is bound to the devices that connect first, as many as it may have at once.": "Ссылка привяжется к тем, кто подключится первым, — столько, сколько ей можно подключений одновременно.",
  "Devices connected with an old app right now lose access at once, though the app may show «connected» for a few more minutes.": "Те, кто сейчас подключён старым приложением, сразу потеряют доступ, хотя приложение ещё несколько минут может показывать «подключено».",
  "Streams and connections": "Потоки и подключения",
  "Streams, at most": "Потоки, не больше",
  "streams|no limit": "без ограничения",
  "For each connection, from 3 to 100. The phone may take fewer.": "На каждое подключение, от 3 до 100. Телефон может взять меньше.",
  "Empty: as on the server, {v1}.": "Пусто: как на сервере, {v1}.",
  "Empty: as on each of its servers.": "Пусто: как на каждом из его серверов.",
  "Bound devices: {v1} of {v2}": "Привязанные устройства: {v1} из {v2}",
  "Device {v1}": "Устройство {v1}",
  "The bindings don't come across: each link is bound again to the devices that connect first.": "Привязки не переносятся: каждая ссылка снова привяжется к тем устройствам, которые подключатся первыми.",
  "The server's main password becomes an ordinary device: an old app can't connect with it any more.": "Главный пароль сервера станет обычным устройством: старое приложение по нему больше не подключится.",
  "Set, but not in force on this server now.": "Включено, но сейчас на этом сервере не действует.",
  "{v1} has no {v2}: on {v3} this stops applying until csqtt 2.6.1 or newer runs there.": "В {v1} нет {v2}: на {v3} это перестанет действовать, пока там не будет работать csqtt 2.6.1 или новее.",
  "From csqtt 2.6.1 on, this applies on {v1} again: {v2}.": "На {v1} снова начнёт действовать (с csqtt 2.6.1): {v2}.",
  // …the settings of the app the owner fixes, and a required App routing rule (card csqtt-client-settings)
  "client settings|{v1} set": "задано: {v1}",
  "client settings|On": "Включена",
  "client settings|Off": "Выключена",
  "Where the box is off, or a number of streams is set, the app shows the setting and people can't change it. From the next connection.":
    "Где галочка снята или задано число потоков, приложение показывает настройку, но изменить её нельзя. Со следующего подключения.",
  "Where the box is off, or the local network is set, the app shows the setting and people can't change it. From the next connection.":
    "Где галочка снята или задана локальная сеть, приложение показывает настройку, но изменить её нельзя. Со следующего подключения.",
  "Dynamic": "Динамически",
  "A set number": "Заданное число",
  "Number of streams": "Число потоков",
  "Streams: a whole number from 3 to 100": "Потоки: целое число от 3 до 100",
  "In total for one connection. With calls «By links» it is divided among the links, at most 10 each.": "Всего на одно подключение. При звонках «По ссылкам» число делится между ссылками, не больше 10 на каждую.",
  "Local network directly": "Локальная сеть напрямую",
  "Old apps don't keep to this. To have the server refuse them, turn on «Only new apps».": "Старые приложения этого не соблюдают. Чтобы сервер их не пускал, включите «Только новые приложения».",
  "Client settings: not a valid setting": "Настройки клиентов: недопустимая настройка",
  "Required rule": "Обязательное правило",
  "app rule|required": "обязательные",
  "Fill in the rule above first.": "Сначала заполните правило выше.",
  "It holds whatever the user chooses: they can only add their own entries to these lists. Old apps take it as an ordinary rule.":
    "Действует, что бы пользователь ни выбрал: он может только добавить своё в эти списки. Старые приложения берут правило как обычное.",
  "bound {v1}, last turned on {v2}": "привязано {v1}, последнее включение {v2}",
  "Unbinding…": "Отвязывается…",
  "Unbind": "Отвязать",
  "None yet: the first device to connect takes a place.": "Пока нет: место займёт первое, что подключится.",
  "When every place is taken, a new device connects only after you unbind one of these, or more if the number was lowered. The time is when a device last turned the VPN on: it may still be on. An app installed again counts as a new device.":
    "Когда все места заняты, новое устройство подключится, только если отвязать одно из этих, а если число уменьшали, то и больше. Время показывает, когда VPN на устройстве включили в последний раз: он может быть ещё включён. Переустановленное приложение считается новым устройством.",
  "Unbind device {v1}?": "Отвязать устройство {v1}?",
  "It loses access at once, though its app may show «connected» for a few more minutes, and it can't connect for 10 minutes. Connect the new phone within that time, or switch the VPN off on the old one: otherwise the old one can take the place back.":
    "Оно сразу потеряет доступ, хотя приложение ещё несколько минут может показывать «подключено», и 10 минут не сможет подключиться. За это время подключите новый телефон или выключите VPN на старом: иначе старый может снова занять место.",
  "The server unbinds it with the node's next sync.": "Сервер отвяжет его при следующей синхронизации ноды.",
  // …a device's own, its group's and the server's: streams, connections, binding (card csqtt-group-controls)
  "By default it is on now: set in the group «{v1}».": "Сейчас по умолчанию включена: так задано в группе «{v1}».",
  "By default it is off now: set in the group «{v1}».": "Сейчас по умолчанию выключена: так задано в группе «{v1}».",
  "By default it is on now: set on the server.": "Сейчас по умолчанию включена: так задано на сервере.",
  "By default it is off now: set on the server.": "Сейчас по умолчанию выключена: так задано на сервере.",
  "By default: as on each of its servers.": "По умолчанию: как на каждом из его серверов.",
  "By default: as on the server.": "По умолчанию: как на сервере.",
  "For this device only: the default doesn't apply.": "Только для этого устройства. Настройка по умолчанию не действует.",
  "For this group's devices: the server's setting doesn't apply.": "Для устройств этой группы. Настройка сервера на них не действует.",
  "bind|By default": "По умолчанию",
  "bind|On": "Включена",
  "bind|Off": "Выключена",
  "As on the server. To set it here, the server needs csqtt newer than 2.6.1 and an updated node.": "Как на сервере. Чтобы задать её здесь, серверу нужны csqtt новее 2.6.1 и обновлённая нода.",
  "Not in force on {v1}: csqtt newer than 2.6.1 and an updated node are needed there.": "Не действует на {v1}: там нужны csqtt новее 2.6.1 и обновлённая нода.",
  "Empty: as in the group «{v2}», {v1}.": "Пусто: как в группе «{v2}», {v1}.",
  "Links on csqtt servers": "Ссылки на серверах csqtt",
  "For each connection, from 3 to 100.": "На каждое подключение, от 3 до 100.",
  "Phones and computers on one link, from 1 to 100.": "Телефонов и компьютеров на одну ссылку, от 1 до 100.",
  "caps|as on the server": "как на сервере",
  "What is set for a device itself counts first. A person in several groups gets the strictest: the lowest number, and binding.": "Что задано у самого устройства, важнее. Если человек в нескольких группах, действует самое строгое: меньшее число и включённая привязка.",
  "This is the default. With their own setting here: {v1}.": "Это настройка по умолчанию. Своя настройка здесь: {v1}.",
  "The server forgets every binding of the devices that follow this setting: their links work on any device. Turned on again, the places go to those who connect first.": "Сервер забудет привязки всех, для кого действует эта настройка: их ссылки заработают на любых устройствах. Если включить её снова, места займут те, кто подключится первым.",
  "{v1} will no longer be bound: the links work on any phone or computer. Turned on again, the places go to those who connect first.": "{v1} больше не будут привязаны: ссылки заработают на любых телефонах и компьютерах. Если включить привязку снова, места займут те, кто подключится первым.",
  "one|{v1} will no longer be bound: the links work on any phone or computer. Turned on again, the places go to those who connect first.": "{v1} больше не будет привязано: ссылка заработает на любых телефонах и компьютерах. Если включить привязку снова, места займут те, кто подключится первым.",
  "csqtt {v1} binds by the server's switch alone: on {v2} what devices and groups have set for themselves stops applying until a newer one runs there.": "В csqtt {v1} привязка включается только для всего сервера: на {v2} своя настройка привязки у устройств и групп перестанет действовать, пока там не будет работать версия новее.",
  "Unbind all": "Отвязать все",
  "Unbind all {v1}?": "Отвязать все {v1}?",
  "They lose access at once, though their apps may show «connected» for a few more minutes, and can't connect for 10 minutes. Connect the phones you need within that time: after it the old ones can take the places back.": "Они сразу потеряют доступ, хотя приложения ещё несколько минут могут показывать «подключено», и 10 минут не смогут подключиться. За это время подключите нужные телефоны: потом старые могут снова занять места.",
  "The server unbinds them with the node's next sync.": "Сервер отвяжет их при следующей синхронизации ноды.",
  "Unbound every device from its csqtt key": "Отвязаны все устройства от ссылки csqtt",
  "Changed group csqtt settings": "Изменены настройки csqtt группы",
  "Continue": "Продолжить",
  "This server takes these settings from csqtt 2.6.1 on.": "Эти настройки работают с csqtt 2.6.1.",
  "Its failover node {v1} can't take these settings yet: it needs the current swg-noded and csqtt 2.6.1 or newer.": "Её резервная нода {v1} ещё не может принять эти настройки: ей нужны текущий swg-noded и csqtt 2.6.1 или новее.",
  "Update this node first: its swg-noded cannot hand a server these settings yet.": "Сначала обновите эту ноду: её swg-noded ещё не умеет передавать серверу эти настройки.",
  "This device is not bound there any more.": "Это устройство там больше не привязано.",
  "Unbound a device from its csqtt key": "Отвязано устройство от ссылки csqtt",
  // ── messages to the users of csqtt servers (1.8.13 card messages, js/messages.js; the panel's refusals and activity verbs) ──
  "Messages": "Сообщения",
  "to the users of csqtt servers — in their app": "пользователям серверов csqtt — в их приложении",
  "New message": "Новое сообщение",
  "Text": "Текст",
  "What to tell your users": "Что сказать пользователям",
  "Plain text: links in the app can't be tapped.": "Только текст: ссылки в приложении не нажимаются.",
  "Only new versions of the app show it: on old ones the message won't be delivered.": "Покажут только новые версии приложения: в старых сообщение не будет доставлено.",
  "msg|To": "Кому",
  "Everyone": "Всем",
  "msg|Chosen": "Выбранным",
  "Add a server, group, person or device…": "Добавить сервер, группу, человека или устройство…",
  "col|Server, group, user or device": "Сервер, группа, человек или устройство",
  "Choose a server, group, person or device.": "Выберите сервер, группу, человека или устройство.",
  "a server that no longer exists": "удалённый сервер",
  "Show for": "Показывать",
  "at most 90 days": "не дольше 90 дней",
  "at most 90 days from when it was first sent": "не дольше 90 дней с первой отправки",
  "as before — {v1}": "как было — {v1}",
  "until {v1}": "до {v1}",
  "Will get it: {v1} on {v2}.": "Получат: {v1} на {v2}.",
  "Nobody to get it yet: they have no active device on a csqtt server.": "Получить пока некому: у них нет действующих устройств на серверах csqtt.",
  "No messages on server {v1}: it needs csqtt 2.6.": "На сервере {v1} сообщений нет: ему нужна csqtt 2.6.",
  "No messages on servers {v1}: they need csqtt 2.6.": "На серверах {v1} сообщений нет: им нужна csqtt 2.6.",
  "Won't get it until then: {v1}.": "До тех пор не получат: {v1}.",
  "msg|Send": "Отправить",
  "Message sent. Phones get it with the nodes' next sync.": "Сообщение отправлено. Телефоны получат его с ближайшей синхронизацией нод.",
  "The message wasn't sent.": "Сообщение не отправлено.",
  "Live messages": "Активные сообщения",
  "No messages yet": "Пока нет сообщений",
  "What you send shows here: to whom, until when, and how many devices already have it.": "Отправленное появится здесь: кому, до какого дня и на скольких устройствах его уже получили.",
  "delivered to {v1} of {v2}": "доставлено на {v1} из {v2}",
  "nobody on csqtt 2.6 yet": "получателей на csqtt 2.6 пока нет",
  "{v1} and {v2} more": "{v1} и ещё {v2}",
  "No csqtt servers": "Нет серверов csqtt",
  "Messages reach the users of csqtt 2.6 servers. This panel has none.": "Сообщения получают пользователи серверов csqtt 2.6. На этой панели таких серверов нет.",
  "Edit message": "Изменить сообщение",
  "Delivered to {v1} of {v2}. Edited, the text replaces the old one on their phones and shows as new again.": "Доставлено на {v1} из {v2}. После правки текст заменится у тех, кто его уже видел, — у них оно снова станет новым.",
  "Message saved.": "Сообщение сохранено.",
  "The message wasn't saved.": "Сообщение не сохранено.",
  "Delete message": "Удалить сообщение",
  "It disappears from your users' apps: at once on a connected phone, on the others at their next connection.": "Оно исчезнет из приложений пользователей: у подключённых сразу, у остальных при следующем подключении.",
  "Message deleted.": "Сообщение удалено.",
  "The message wasn't deleted.": "Сообщение не удалено.",
  "This message is gone — it was deleted or has expired": "Этого сообщения больше нет — его удалили или истёк его срок",
  "The message has no text": "В сообщении нет текста",
  "The message is longer than 1000 characters": "Сообщение длиннее 1000 символов",
  "The message holds a control character (a tab, say) — only line breaks are allowed": "В сообщении есть управляющий символ (например, табуляция) — можно только переносы строк",
  "The message holds a broken character (half of an emoji, say) — delete it and type it again": "В тексте сломанный символ (например, половина эмодзи) — удалите его и наберите заново",
  "Already 20 live messages — delete one to send a new one": "Активных уже 20 — удалите одно, чтобы отправить новое",
  "“Who” must be everyone or a list of servers, groups, users and devices": "«Кому» — это все или список серверов, групп, пользователей и устройств",
  "A chosen server, group, user or device no longer exists — reload and choose again": "Выбранного сервера, группы, пользователя или устройства больше нет — обновите страницу и выберите снова",
  "Choose everyone, or at least one server, group, user or device": "Выберите «Всем» или хотя бы один сервер, группу, пользователя или устройство",
  "Show it for 1 to 90 days": "Срок показа — от 1 до 90 дней",
  "Created message": "Отправлено сообщение",
  "Edited message": "Изменено сообщение",
  "Deleted message": "Удалено сообщение",
};

/* Counted nouns. Russian selects between three forms by the last digit, with a correction for the
   teens (11–14 take the "many" form despite ending in 1–4) — see plural() in js/i18n.js.
   Order: [1 пир, 2 пира, 5 пиров]. */
export const PLURALS = {
  day: ["день", "дня", "дней"],                                  // a message's «Показывать» (card messages)
  "on|server": ["сервере", "серверах", "серверах"],              // «Получат: 3 устройства на 2 серверах» (card messages) — after «на»
  // The text view's line counter: «12 строк».
  line: ["строка", "строки", "строк"],
  // The rule field's cost meter: "4 entries · 1.2M names · 340k networks".
  entry: ["запись", "записи", "записей"],
  // A list's own size line, shown on every badge and every catalog row.
  host: ["домен", "домена", "доменов"],
  net: ["сеть", "сети", "сетей"],
  name: ["имя", "имени", "имён"],
  network: ["сеть", "сети", "сетей"],
  // The Tier-2 caution: «Всего 4 символа» — the count sits in front, so nominative is right.
  character: ["символ", "символа", "символов"],
  // §12.1's cap, and the node's truncation note. NOT `pattern` on its own: a zone is a pattern too and is
  // not counted here — only the three kinds matched as text are, which is what the limit is about.
  "text pattern": ["текстовый шаблон", "текстовых шаблона", "текстовых шаблонов"],
  // a LIST's own size line, which counts all six pattern kinds — not the three the cap above counts
  pattern: ["шаблон", "шаблона", "шаблонов"],
  // Genitive — this slot sits after «у» ("у 2 пользователей"), where the nominative "пользователя" is wrong.
  "gen|user": ["пользователя", "пользователей", "пользователей"],
  // Genitive after «из» — the range download's progress: «ждём 1 из 1 сервера», «из 21 сервера», «из 5 серверов».
  "gen|server": ["сервера", "серверов", "серверов"],
  "dead link": ["мёртвая ссылка", "мёртвые ссылки", "мёртвых ссылок"],
  domain: ["домен", "домена", "доменов"],
  "threat-IP": ["опасный IP", "опасных IP", "опасных IP"],
  category: ["категория", "категории", "категорий"],
  "VK link": ["VK-ссылка", "VK-ссылки", "VK-ссылок"],
  "call link": ["ссылка на звонок", "ссылки на звонки", "ссылок на звонки"],
  link: ["связь", "связи", "связей"],
  node: ["нода", "ноды", "нод"],
  user: ["пользователь", "пользователя", "пользователей"],
  interface: ["интерфейс", "интерфейса", "интерфейсов"],
  "Auto interface": ["интерфейс на «Авто»", "интерфейса на «Авто»", "интерфейсов на «Авто»"],
  server: ["сервер", "сервера", "серверов"],
  update: ["обновление", "обновления", "обновлений"],
  // Prepositional case — this slot sits after «на» ("на 1 ноде"), where the nominative "нода" is wrong.
  // English has no entry, so plural() strips the prefix and still reads "1 node" / "2 nodes".
  "prep|node": ["ноде", "нодах", "нодах"],
  record: ["запись", "записи", "записей"],
  "destination": ["назначение", "назначения", "назначений"],
  "new host": ["новый домен", "новых домена", "новых доменов"],
  "prefix": ["префикс", "префикса", "префиксов"],
  "proxy": ["прокси", "прокси", "прокси"],
  "cap|Device": ["устройство", "устройства", "устройств"],
  target: ["назначение", "назначения", "назначений"],
  "cap|Node": ["нода", "ноды", "нод"],
  "WDTT server": ["сервер WDTT", "сервера WDTT", "серверов WDTT"],   // the u-pc / servbub badges: capitalised in English, ordinary in Russian
  version: ["версия", "версии", "версий"],
  connection: ["подключение", "подключения", "подключений"],
  change: ["изменение", "изменения", "изменений"],
  device: ["устройство", "устройства", "устройств"],
  stream: ["поток", "потока", "потоков"],   // a server's live streams (one TURN allocation each) — the online list (card 7)
  exception: ["исключение", "исключения", "исключений"],
  filter: ["фильтр", "фильтра", "фильтров"],
  packet: ["пакет", "пакета", "пакетов"],
  // the disguise's size, counted as its packets are: «226 байт», «1 232 байта», «1 байт»
  byte: ["байт", "байта", "байт"],
  list: ["список", "списка", "списков"],
  rule: ["правило", "правила", "правил"],
  // Prepositional case — these two sit after «в» / «на» ("в 3 правилах на 2 интерфейсах"), where the
  // nominative "правила" / "интерфейса" is wrong. English has no entry, so plural() strips the prefix and
  // still reads "3 rules" / "2 interfaces".
  "prep|rule": ["правиле", "правилах", "правилах"],
  "prep|interface": ["интерфейсе", "интерфейсах", "интерфейсах"],
  IP: ["IP", "IP", "IP"],   // indeclinable acronym: one form covers every count
  issue: ["проблему", "проблемы", "проблем"],
  "nom|issue": ["проблема", "проблемы", "проблем"],   // SUBJECT ("1 проблема на этой ноде"); bare `issue` stays accusative for "исправить / можно починить"
  group: ["группа", "группы", "групп"],   // nominative: «Доступ: 2 группы» (user groups) and the attention list's own groups
  member: ["участник", "участника", "участников"],
  "cap|Member": ["участник", "участника", "участников"],   // the groups grid's count column: capitalised in English, ordinary in Russian   // a group's members — after a colon or a name, never a verb's subject
  person: ["человек", "человека", "человек"],        // how many PEOPLE a user's devices reach — «Доступны устройства: 2 человека»
  minute: ["минуты", "минут", "минут"],          // reads after "больше" (genitive): больше 1 минуты / 5 минут
  address: ["адрес", "адреса", "адресов"],
  "sub link": ["ссылка", "ссылки", "ссылок"],   // a subscription URL — NOT `link`, which is a mesh link ("связь")
  "broken address": ["неверный адрес", "неверных адреса", "неверных адресов"],
  config: ["конфиг", "конфига", "конфигов"],
  // The blocked-categories bubble: «5 сайтов». Was reaching pluralWord with no table at all, so it
  // rendered the English "s"-plural — invisible until the audit learned to see pluralWord() nouns.
  site: ["сайт", "сайта", "сайтов"],
  // A borrowed acronym does not decline in Russian — «1 vCPU», «8 vCPU» — so all three forms are equal.
  // Kept in the table anyway rather than special-cased in code: the noun table is where plural lives.
  vCPU: ["vCPU", "vCPU", "vCPU"],
  CPU: ["CPU", "CPU", "CPU"],
  // the port-scan tile: «3 источника · за 24 ч». Was "source" + (n===1?"":"s"), an English-only plural.
  source: ["источник", "источника", "источников"],   // T-10's transfer summary counts stored client configs

};
