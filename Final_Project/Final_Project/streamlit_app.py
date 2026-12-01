from datetime import datetime
from pathlib import Path

import streamlit as st


APP_DIR = Path(__file__).resolve().parent
MENU_FILE = APP_DIR / "menu_config.txt"
ORDERS_FILE = APP_DIR / "orders.txt"
CUSTOMERS_FILE = APP_DIR / "customers.txt"

MENU_CATEGORIES = {
    "PIZZA SIZE": "sizes",
    "PIZZA CHOICE": "pizzas",
    "PIZZA TYPE": "crusts",
    "DRINK": "drinks",
    "SIDE": "sides",
}

# Editable sample prices for review; update these before using the menu for real sales.
PIZZA_SIZE_PRICES = {
    "Small": 999,
    "Medium": 1299,
    "Large": 1599,
    "Extra Large": 1899,
}
DRINK_PRICES = {
    "Water": 150,
    "Coke": 249,
    "Dr. Pepper": 249,
    "Lemonade": 249,
    "Sweet Tea": 249,
    "Beer": 499,
}
SIDE_PRICES = {
    "5 Count Hot Wings": 899,
    "Jalapeno Chips": 399,
    "Mozzarella Sticks with Marinara": 699,
}
DELIVERY_FEE = 349

ORDER_WIDGET_KEYS = (
    "customer_name",
    "phone_number",
    "pizza_size",
    "pizza_choice",
    "pizza_crust",
    "drink",
    "side",
    "fulfillment",
    "street_address",
    "city",
    "postal_code",
    "delivery_notes",
)


def load_menu():
    menu = {}
    with MENU_FILE.open("r", encoding="utf-8") as menu_file:
        for line_number, line in enumerate(menu_file, start=1):
            parts = [part.strip() for part in line.split(",")]
            if not parts or not parts[0]:
                continue

            category = parts[0]
            if category not in MENU_CATEGORIES:
                raise ValueError(f"Unknown menu category on line {line_number}: {category}")
            if category in menu:
                raise ValueError(f"Duplicate menu category on line {line_number}: {category}")

            options = [option for option in parts[1:] if option]
            if not options:
                raise ValueError(f"No menu options on line {line_number}: {category}")
            menu[category] = options

    missing = set(MENU_CATEGORIES) - set(menu)
    if missing:
        raise ValueError(f"Missing menu categories: {', '.join(sorted(missing))}")

    return {name: menu[category] for category, name in MENU_CATEGORIES.items()}


def dollars(cents):
    return f"${cents / 100:.2f}"


def order_lines(order):
    lines = [
        (f"{order['size']} {order['pizza']} pizza ({order['crust']})", order["pizza_price"]),
        (order["drink"], order["drink_price"]),
        (order["side"], order["side_price"]),
    ]
    if order["fulfillment"] == "Delivery":
        lines.append(("Delivery fee", DELIVERY_FEE))
    return lines


def order_total(order):
    return sum(price for _, price in order_lines(order))


def save_order(order):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    record = [
        f"Timestamp: {timestamp}",
        f"Customer: {order['customer_name']}",
        f"Phone number: {order['phone_number']}",
        f"Size: {order['size']}",
        f"Pizza: {order['pizza']}",
        f"Crust: {order['crust']}",
        f"Drink: {order['drink']}",
        f"Side: {order['side']}",
        f"Fulfillment: {order['fulfillment']}",
        f"Pizza price: {dollars(order['pizza_price'])}",
        f"Drink price: {dollars(order['drink_price'])}",
        f"Side price: {dollars(order['side_price'])}",
    ]
    if order["fulfillment"] == "Delivery":
        record.extend(
            [
                f"Delivery fee: {dollars(DELIVERY_FEE)}",
                f"Delivery address: {order['delivery_address']}",
            ]
        )
        if order["delivery_notes"]:
            record.append(f"Delivery notes: {order['delivery_notes']}")
    record.extend(
        [
            f"Estimated total: {dollars(order_total(order))}",
            "Payment: Not collected",
            "",
        ]
    )
    existing = ORDERS_FILE.read_text(encoding="utf-8") if ORDERS_FILE.exists() else ""
    normalized_existing = existing.replace("\r\n", "\n")
    separator = ""
    if normalized_existing and not normalized_existing.endswith("\n\n"):
        separator = "\n" if normalized_existing.endswith("\n") else "\n\n"
    with ORDERS_FILE.open("a", encoding="utf-8") as order_file:
        order_file.write(separator + "\n".join(record) + "\n")
    return timestamp


def save_customer(order):
    with CUSTOMERS_FILE.open("a", encoding="utf-8") as customer_file:
        customer_file.write(f"{order['customer_name']},{order['phone_number']}\n")


def read_order_blocks():
    try:
        content = ORDERS_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []

    blocks = []
    for block in content.replace("\r\n", "\n").split("\n\n"):
        raw = block.strip()
        if not raw:
            continue
        fields = {}
        for line in raw.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip()
        blocks.append({"raw": raw, "fields": fields})
    return blocks


def write_order_blocks(blocks):
    content = "\n\n".join(block["raw"] for block in blocks)
    if content:
        content += "\n\n"
    ORDERS_FILE.write_text(content, encoding="utf-8")


def render_order_summary(order):
    st.subheader("Order summary")
    for label, price in order_lines(order):
        st.write(f"{label}  ·  {dollars(price)}")
    st.divider()
    st.markdown(f"### Estimated total: {dollars(order_total(order))}")
    st.caption("Sample prices for review. Tax is not calculated, and no payment is processed.")


def make_order(menu):
    st.subheader("1. Your details")
    name_col, phone_col = st.columns(2)
    with name_col:
        customer_name = st.text_input("Name", key="customer_name")
    with phone_col:
        phone_number = st.text_input("Phone number", key="phone_number")

    st.subheader("2. Build your pizza")
    first_col, second_col = st.columns(2)
    with first_col:
        size = st.selectbox("Pizza size", menu["sizes"], key="pizza_size")
        pizza = st.selectbox("Pizza", menu["pizzas"], key="pizza_choice")
    with second_col:
        crust = st.selectbox("Crust", menu["crusts"], key="pizza_crust")
        drink = st.selectbox("Drink", menu["drinks"], key="drink")
        side = st.selectbox("Side", menu["sides"], key="side")

    st.subheader("3. Pickup or delivery")
    fulfillment = st.radio(
        "How would you like your order?",
        ("Pickup", "Delivery"),
        horizontal=True,
        key="fulfillment",
    )
    delivery_address = ""
    delivery_notes = ""
    if fulfillment == "Delivery":
        address_col, city_col, postal_col = st.columns([2, 1, 1])
        with address_col:
            street = st.text_input("Street address", key="street_address")
        with city_col:
            city = st.text_input("City", key="city")
        with postal_col:
            postal_code = st.text_input("Postal code", key="postal_code")
        delivery_notes = st.text_input(
            "Delivery notes (optional)", key="delivery_notes"
        ).strip()
        delivery_address = ", ".join(
            value.strip() for value in (street, city, postal_code) if value.strip()
        )

    return {
        "customer_name": customer_name.strip(),
        "phone_number": phone_number.strip(),
        "size": size,
        "pizza": pizza,
        "crust": crust,
        "drink": drink,
        "side": side,
        "fulfillment": fulfillment,
        "delivery_address": delivery_address,
        "delivery_notes": delivery_notes,
        "street_address": st.session_state.get("street_address", "").strip(),
        "city": st.session_state.get("city", "").strip(),
        "postal_code": st.session_state.get("postal_code", "").strip(),
        "pizza_price": PIZZA_SIZE_PRICES[size],
        "drink_price": DRINK_PRICES[drink],
        "side_price": SIDE_PRICES[side],
    }


def render_review(order):
    st.subheader("Review your order")
    details_col, total_col = st.columns([3, 2])
    with details_col:
        st.write(f"**Customer:** {order['customer_name']}")
        st.write(f"**Phone:** {order['phone_number']}")
        st.write(f"**Fulfillment:** {order['fulfillment']}")
        if order["fulfillment"] == "Delivery":
            st.write(f"**Delivery address:** {order['delivery_address']}")
            if order["delivery_notes"]:
                st.write(f"**Delivery notes:** {order['delivery_notes']}")
        st.divider()
        for label, price in order_lines(order):
            st.write(f"{label}  ·  {dollars(price)}")
    with total_col:
        st.metric("Estimated total", dollars(order_total(order)))
        st.caption("Sample prices; tax is not calculated. No payment is processed.")

    confirm_col, edit_col = st.columns(2)
    with confirm_col:
        confirm = st.button("Confirm and place order", type="primary", use_container_width=True)
    with edit_col:
        edit = st.button("Edit order", use_container_width=True)

    if edit:
        for key in ORDER_WIDGET_KEYS:
            if key in order:
                st.session_state[key] = order[key]
        st.session_state.pop("order_to_review", None)
        st.rerun()

    if confirm:
        try:
            timestamp = save_order(order)
        except OSError as error:
            st.error(f"Could not save your order: {error}")
            return

        try:
            save_customer(order)
        except OSError as error:
            st.warning(f"Your order was saved, but customer details could not be saved: {error}")

        completed_order = order.copy()
        completed_order["timestamp"] = timestamp
        st.session_state["confirmed_order"] = completed_order
        st.session_state.pop("order_to_review", None)
        st.rerun()


def render_receipt(order):
    st.success("Your order is confirmed!")
    st.subheader("Julian's Pizza receipt")
    st.caption(f"Placed {order['timestamp']}")
    st.write(f"**Customer:** {order['customer_name']}")
    st.write(f"**Phone:** {order['phone_number']}")
    st.write(f"**Fulfillment:** {order['fulfillment']}")
    if order["fulfillment"] == "Delivery":
        st.write(f"**Delivery address:** {order['delivery_address']}")
        if order["delivery_notes"]:
            st.write(f"**Delivery notes:** {order['delivery_notes']}")
    for label, price in order_lines(order):
        st.write(f"{label}  ·  {dollars(price)}")
    st.divider()
    st.markdown(f"### Estimated total: {dollars(order_total(order))}")
    st.caption("No payment was collected. These are sample prices for review.")

    if st.button("Start a new order", type="primary"):
        st.session_state.pop("confirmed_order", None)
        for key in ORDER_WIDGET_KEYS:
            st.session_state.pop(key, None)
        st.rerun()


def render_past_order_management():
    st.header("Manage past orders")
    st.write(
        "Delete all saved orders matching the exact customer name and phone number. "
        "This permanently removes the matching records from the local order file."
    )
    with st.form("delete_past_orders"):
        name = st.text_input("Customer name")
        phone = st.text_input("Phone number")
        confirm_delete = st.checkbox("I understand this deletion cannot be undone.")
        submitted = st.form_submit_button("Delete matching orders")

    if not submitted:
        return
    if not name.strip() or not phone.strip():
        st.error("Enter both the customer name and phone number.")
        return
    if not confirm_delete:
        st.error("Confirm the deletion before continuing.")
        return

    try:
        blocks = read_order_blocks()
    except OSError as error:
        st.error(f"Could not read past orders: {error}")
        return

    matches = [
        block
        for block in blocks
        if block["fields"].get("Customer", "").casefold() == name.strip().casefold()
        and block["fields"].get("Phone number", "").strip() == phone.strip()
    ]
    if not matches:
        st.info("No past orders matched that name and phone number.")
        return

    remaining = [block for block in blocks if block not in matches]
    try:
        write_order_blocks(remaining)
    except OSError as error:
        st.error(f"Could not delete past orders: {error}")
        return
    st.success(f"Deleted {len(matches)} matching order(s).")


st.set_page_config(
    page_title="Julian's Pizza!",
    page_icon="🍕",
    layout="wide",
)
st.markdown(
    """
    <style>
    .stApp { background: #fffaf2; color: #292621; }
    [data-testid="stHeader"] { background: rgba(255, 250, 242, 0.9); }
    [data-testid="stSidebar"] { background: #f3eadc; }
    h1, h2, h3 { color: #30241f; }
    [data-testid="stRadio"] label { color: #30241f; }
    .stButton > button {
        border-radius: 10px;
        border: 1px solid #a92d22;
        background: #b93428;
        color: #ffffff;
        font-weight: 650;
        min-height: 2.7rem;
    }
    .stButton > button:hover { background: #94291f; border-color: #94291f; color: #ffffff; }
    [data-testid="stMetric"] {
        background: #f5eee3;
        border: 1px solid #e8ddce;
        border-radius: 12px;
        padding: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Julian's Pizza!")
st.caption("Your neighborhood pizza stop. Pick your favorites, then review before confirming.")

try:
    menu = load_menu()
    unpriced = (
        set(menu["sizes"]) - set(PIZZA_SIZE_PRICES)
        | set(menu["drinks"]) - set(DRINK_PRICES)
        | set(menu["sides"]) - set(SIDE_PRICES)
    )
    if unpriced:
        raise ValueError(
            "Add sample prices in streamlit_app.py for: "
            + ", ".join(sorted(unpriced))
        )
except (OSError, ValueError) as error:
    st.error(f"Could not load the menu: {error}")
    st.stop()

page = st.radio(
    "Navigation",
    ("Build an order", "Manage past orders"),
    horizontal=True,
    label_visibility="collapsed",
    key="navigation",
)

if page == "Manage past orders":
    render_past_order_management()
else:
    confirmed_order = st.session_state.get("confirmed_order")
    order_to_review = st.session_state.get("order_to_review")

    if confirmed_order:
        render_receipt(confirmed_order)
    elif order_to_review:
        render_review(order_to_review)
    else:
        order_col, summary_col = st.columns([3, 2], gap="large")
        with order_col:
            order = make_order(menu)
        with summary_col:
            render_order_summary(order)

        if st.button("Review order", type="primary", use_container_width=True):
            missing = []
            if not order["customer_name"]:
                missing.append("name")
            if not order["phone_number"]:
                missing.append("phone number")
            if order["fulfillment"] == "Delivery":
                delivery_values = (
                    st.session_state.get("street_address", "").strip(),
                    st.session_state.get("city", "").strip(),
                    st.session_state.get("postal_code", "").strip(),
                )
                if not all(delivery_values):
                    missing.append("street address, city, and postal code")
            if missing:
                st.error("Please provide your " + " and ".join(missing) + ".")
            else:
                st.session_state["order_to_review"] = order
                st.rerun()

st.divider()
st.caption(
    "Sample prices are editable in the app code. Orders and customer details are saved "
    "to local text files; no online payment is collected."
)
