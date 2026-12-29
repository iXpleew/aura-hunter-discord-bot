import sqlite3
from message_class import Message
from datetime import datetime

DATABASE_PATH : str = '../data/discord_data.sqlite'
TEST_DAYS = (
    "2026-06-06", "2026-06-11", "2026-06-12", "2026-06-13", "2026-06-27",
    "2026-06-28", "2026-07-01", "2026-07-03", "2026-07-10", "2026-07-15",
    "2026-07-25", "2026-07-30", "2026-07-31", "2026-08-01", "2026-08-03",
    "2026-08-06", "2026-08-14", "2026-08-15", "2026-08-31", "2026-09-20",
    "2026-09-21", "2026-09-27", "2026-10-12", "2026-10-22", "2026-10-26",
    "2026-11-03", "2026-11-06", "2026-11-09", "2026-11-15", "2026-11-17",
)

def insert_users(users: list[tuple[int, str]]) -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    cursor.execute("""
    PRAGMA foreign_keys = ON;""")

    for member in users:
        member_id, member_name = member

        cursor.execute("""
        INSERT INTO DISCORD_USERS (user_id, user_name)
        VALUES (?, ?)
        ON CONFLICT(user_id)
        DO UPDATE SET user_name = excluded.user_name;""", (member_id, member_name))

    connection.commit()
    connection.close()


def insert_channels(channels: list[tuple[int,str]]) -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    cursor.execute("""
    PRAGMA foreign_keys = ON;""")

    for channel in channels:
        channel_id, channel_name = channel
        cursor.execute("""
        INSERT INTO DISCORD_CHANNELS (channel_id, channel_name)
        VALUES(?,?)
        ON CONFLICT(channel_id)
        DO UPDATE SET channel_name = excluded.channel_name;""", (channel_id, channel_name))

    connection.commit()
    connection.close()


def insert_roles(roles: list[tuple[int, str]]) -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    cursor.execute("""
    PRAGMA foreign_keys = ON;""")

    for role in roles:
        role_id, role_name = role
        cursor.execute("""
        INSERT INTO DISCORD_ROLES (role_id, role_name)
        VALUES(?,?)
        ON CONFLICT(role_id)
        DO UPDATE SET role_name = excluded.role_name;""", (role_id, role_name))

    connection.commit()
    connection.close()


def insert_message(m_id: int, m_content: str, m_time: str, m_user_id: int, m_channel_id: int, m_response_id: str) -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    cursor.execute("""
    PRAGMA foreign_keys = ON;""")
    cursor.execute("""
    INSERT INTO DISCORD_MESSAGES (message_id, content, time_sent, user_id, channel_id, response_to)
    VALUES(?,?,?,?,?,?)
    ON CONFLICT(message_id)
    DO UPDATE SET content = excluded.content, time_sent = excluded.time_sent, user_id = excluded.user_id, channel_id = excluded.channel_id, response_to = excluded.response_to;""",
                   (m_id, m_content, m_time, m_user_id, m_channel_id, m_response_id))

    connection.commit()
    connection.close()


def get_username_by_id(user_id: int) -> str:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    name = cursor.execute("""
    SELECT user_name FROM DISCORD_USERS WHERE user_id = ?""", (user_id,)).fetchone()[0]
    connection.close()
    return name


def insert_aura_messages(messages_with_aura: dict, who_evaluated: str) -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    cursor.execute("""
    PRAGMA foreign_keys = ON;""")
    for message_id, aura_classification in messages_with_aura.items():
        connection = sqlite3.connect(DATABASE_PATH)
        cursor = connection.cursor()
        cursor.execute("""
        INSERT INTO DISCORD_MESSAGES_AURA (message_id, aura_points, who_evaluated, date)
        VALUES(?,?,?,?); """, (message_id, aura_classification, who_evaluated, datetime.now().replace(microsecond=0, tzinfo=None)))
        connection.commit()

    connection.close()


def create_messages_object_list(message_list: list) -> list:
    message_objects = []
    for message in message_list:
        mes_id, mes_content, mes_time_sent, mes_user_id, mes_channel_id, mes_response_id = message
        new_message_obj = Message(mes_id, mes_content,
                                  datetime.fromisoformat(mes_time_sent).replace(microsecond=0, tzinfo=None),
                                  mes_user_id, mes_channel_id, mes_response_id)
        message_objects.append(new_message_obj)
    return message_objects


def get_specific_messages(message_keyword: str) -> list:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    message_list = list(cursor.execute("""
                    SELECT mes.* FROM DISCORD_MESSAGES mes
                    LEFT JOIN DISCORD_MESSAGES_AURA aur on mes.message_id = aur.message_id
                    where aur.message_id is NULL and
                    mes.content like ?""", (f"%{message_keyword}%",)))

    connection.close()
    return create_messages_object_list(message_list)


def print_evaluated_messages() -> None:
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    cursor.execute("""
    PRAGMA foreign_keys = ON;""")
    messages_list = list(cursor.execute("""
                    SELECT mes.content FROM DISCORD_MESSAGES mes
                    join DISCORD_MESSAGES_AURA aur on mes.message_id = aur.message_id;"""))
    connection.close()
    print(messages_list)


def print_messages(message_list: list) -> None:
    for message in message_list:
        print(f"{get_username_by_id(message.user_id)}: {message.content}")


def get_random_messages():
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    placeholders = ", ".join("?" * len(TEST_DAYS))
    message_list = list(cursor.execute(f"""
                    SELECT mes.* FROM DISCORD_MESSAGES mes
                    LEFT JOIN DISCORD_MESSAGES_AURA aur ON mes.message_id = aur.message_id
                    where aur.message_id is NULL
                    and date(mes.time_sent) not in ({placeholders})
                    ORDER BY random()
                    limit 5;""", TEST_DAYS))
    connection.close()
    return create_messages_object_list(message_list)

# time between will be like 30 minutes

def get_context_from_messages(message_list: list):
    for message in message_list:
        connection = sqlite3.connect(DATABASE_PATH)
        cursor = connection.cursor()

        dates_time_from_bd = list(cursor.execute("""
                    SELECT message_id, content, user_id, time_sent, response_to from DISCORD_MESSAGES
                    where channel_id = ? 
                        and message_id < ?
                        and datetime(time_sent) >= datetime(?, '-30 minutes')
                    limit 2;""", (message.channel_id, message.id, message.timestamp)))
        connection.close()
        print(dates_time_from_bd)
        print(message.timestamp)
        break
    pass