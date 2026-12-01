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
    "pizza_quantity",
    "drink",
    "drink_quantity",
    "side",
    "side_quantity",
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
    pizza_quantity = order.get("pizza_quantity", 1)
    drink_quantity = order.get("drink_quantity", 1)
    side_quantity = order.get("side_quantity", 1)
    pizza_label = f"{order['size']} {order['pizza']} pizza ({order['crust']})"
    drink_label = order["drink"]
    side_label = order["side"]
    if pizza_quantity > 1:
        pizza_label = f"{pizza_quantity} x {pizza_label}"
    if drink_quantity > 1:
        drink_label = f"{drink_quantity} x {drink_label}"
    if side_quantity > 1:
        side_label = f"{side_quantity} x {side_label}"
    lines = [
        (pizza_label, order["pizza_price"] * pizza_quantity),
        (drink_label, order["drink_price"] * drink_quantity),
        (side_label, order["side_price"] * side_quantity),
    ]
    if order["fulfillment"] == "Delivery":
        lines.append(("Delivery fee", DELIVERY_FEE))
    return lines


def order_total(order):
    return sum(price for _, price in order_lines(order))


def is_valid_phone_number(phone_number):
    allowed_characters = set("0123456789 +-.()")
    digits = [character for character in phone_number if character.isdigit()]
    return (
        7 <= len(digits) <= 15
        and all(character in allowed_characters for character in phone_number)
    )


def validate_order(order):
    errors = []
    if not order["customer_name"]:
        errors.append("Enter your name.")
    if not order["phone_number"]:
        errors.append("Enter your phone number.")
    elif not is_valid_phone_number(order["phone_number"]):
        errors.append("Enter a phone number with 7 to 15 digits.")

    if order["fulfillment"] == "Delivery":
        if not order["street_address"]:
            errors.append("Enter a street address for delivery.")
        if not order["city"]:
            errors.append("Enter a city for delivery.")
        if not order["postal_code"]:
            errors.append("Enter a postal code for delivery.")
    return errors


def save_order(order):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    record = [
        f"Timestamp: {timestamp}",
        f"Customer: {order['customer_name']}",
        f"Phone number: {order['phone_number']}",
        f"Size: {order['size']}",
        f"Pizza: {order['pizza']}",
        f"Pizza quantity: {order.get('pizza_quantity', 1)}",
        f"Crust: {order['crust']}",
        f"Drink: {order['drink']}",
        f"Drink quantity: {order.get('drink_quantity', 1)}",
        f"Side: {order['side']}",
        f"Side quantity: {order.get('side_quantity', 1)}",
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
        phone_number = st.text_input(
            "Phone number",
            help="Use 7 to 15 digits. Spaces, +, hyphens, periods, and parentheses are okay.",
            key="phone_number",
        )

    st.subheader("2. Build your pizza")
    st.caption("Choose one preset pizza style; custom toppings are not available yet.")
    first_col, second_col = st.columns(2)
    with first_col:
        size = st.selectbox("Pizza size", menu["sizes"], key="pizza_size")
        pizza = st.selectbox("Pizza", menu["pizzas"], key="pizza_choice")
    with second_col:
        crust = st.selectbox("Crust", menu["crusts"], key="pizza_crust")
        drink = st.selectbox("Drink", menu["drinks"], key="drink")
        side = st.selectbox("Side", menu["sides"], key="side")

    st.caption("Choose quantities for your selected pizza, drink, and side (up to 20 each).")
    quantity_cols = st.columns(3)
    with quantity_cols[0]:
        pizza_quantity = st.number_input(
            "Pizzas", min_value=1, max_value=20, value=1, step=1, key="pizza_quantity"
        )
    with quantity_cols[1]:
        drink_quantity = st.number_input(
            "Drinks", min_value=1, max_value=20, value=1, step=1, key="drink_quantity"
        )
    with quantity_cols[2]:
        side_quantity = st.number_input(
            "Sides", min_value=1, max_value=20, value=1, step=1, key="side_quantity"
        )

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
        "pizza_quantity": pizza_quantity,
        "drink": drink,
        "drink_quantity": drink_quantity,
        "side": side,
        "side_quantity": side_quantity,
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
    .block-container { max-width: 1240px; padding-top: 1.8rem; }
    h1, h2, h3 { color: #30241f; }
    [data-testid="stWidgetLabel"] p,
    [data-testid="stTextInput"] label,
    [data-testid="stTextInput"] label p,
    [data-testid="stSelectbox"] label,
    [data-testid="stSelectbox"] label p,
    [data-testid="stRadio"] p,
    [data-testid="stCheckbox"] p {
        color: #50483e !important;
        opacity: 1 !important;
        font-weight: 600;
    }
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {
        background: #fffdf8 !important;
        border: 1px solid #d8cbb8 !important;
        border-radius: 10px !important;
        color: #292621 !important;
    }
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder {
        color: #82786b !important;
        opacity: 1;
    }
    [data-baseweb="select"] > div {
        background: #fffdf8 !important;
        border-color: #d8cbb8 !important;
        color: #292621 !important;
    }
    [data-baseweb="select"] input,
    [data-baseweb="select"] span { color: #292621 !important; }
    [data-testid="stSelectbox"] [role="combobox"] {
        background: #fffdf8 !important;
        border: 0 !important;
        color: #292621 !important;
    }
    [data-testid="stSelectbox"] [role="group"] {
        background: #fffdf8 !important;
        border: 1px solid #d8cbb8 !important;
        border-radius: 10px !important;
    }
    [role="listbox"] { background: #fffdf8 !important; }
    [role="option"] { color: #292621 !important; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #e8ddce !important;
        border-radius: 18px !important;
        background: rgba(255, 255, 255, 0.62);
        box-shadow: 0 8px 26px rgba(68, 43, 26, 0.045);
    }
    .pizza-hero {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1.5rem;
        margin: 0 0 1.5rem;
        padding: 2rem 2.25rem;
        overflow: hidden;
        border: 1px solid rgba(255, 255, 255, 0.18);
        border-radius: 24px;
        background:
            radial-gradient(circle at 85% 48%, rgba(255, 233, 190, 0.2), transparent 25%),
            linear-gradient(120deg, #84271f 0%, #b93428 58%, #cf6340 100%);
        color: #fffaf2;
    }
    .pizza-hero-copy { max-width: 720px; }
    .pizza-eyebrow {
        margin: 0 0 0.65rem;
        color: #f1d9a8;
        font-size: 0.78rem;
        font-weight: 750;
        letter-spacing: 0.13em;
    }
    .pizza-hero h1 {
        margin: 0;
        color: #fffaf2;
        font-family: Georgia, serif;
        font-size: clamp(2.3rem, 5vw, 3.8rem);
        line-height: 1.04;
    }
    .pizza-hero h1 span { color: #dce8c8; }
    .pizza-hero-copy > p:not(.pizza-eyebrow) {
        margin: 0.8rem 0 1rem;
        color: #fff3e4;
        font-size: 1.05rem;
    }
    .pizza-hero-tags { display: flex; flex-wrap: wrap; gap: 0.55rem; }
    .pizza-hero-tags span {
        padding: 0.34rem 0.72rem;
        border: 1px solid rgba(255, 250, 242, 0.34);
        border-radius: 999px;
        background: rgba(255, 250, 242, 0.1);
        color: #fffaf2;
        font-size: 0.82rem;
    }
    .pizza-hero-art {
        flex: 0 0 auto;
        padding-right: 1rem;
        font-size: clamp(3.8rem, 9vw, 6.5rem);
        filter: drop-shadow(0 12px 12px rgba(54, 25, 16, 0.22));
        transform: rotate(-10deg);
    }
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
    @media (max-width: 640px) {
        .pizza-hero { padding: 1.5rem; border-radius: 18px; }
        .pizza-hero-art { display: none; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="pizza-hero">
      <div class="pizza-hero-copy">
        <p class="pizza-eyebrow">JULIAN'S PIZZA · MADE YOUR WAY</p>
        <h1>Good pizza.<br><span>Great company.</span></h1>
        <p>Pick a classic, choose your crust, and get dinner started.</p>
        <div class="pizza-hero-tags">
          <span>Pickup or delivery</span>
          <span>Made to order</span>
        </div>
      </div>
      <div class="pizza-hero-art" aria-hidden="true">🍕</div>
    </section>
    """,
    unsafe_allow_html=True,
)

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
        with st.container(border=True):
            render_receipt(confirmed_order)
    elif order_to_review:
        with st.container(border=True):
            render_review(order_to_review)
    else:
        order_col, summary_col = st.columns([3, 2], gap="large")
        with order_col:
            with st.container(border=True):
                order = make_order(menu)
        with summary_col:
            with st.container(border=True):
                render_order_summary(order)

        if st.button("Review order", type="primary", use_container_width=True):
            errors = validate_order(order)
            if errors:
                st.error("Please correct the following before reviewing:")
                for error in errors:
                    st.write(f"- {error}")
            else:
                st.session_state["order_to_review"] = order
                st.rerun()

st.divider()
st.caption(
    "Sample prices are editable in the app code. Orders and customer details are saved "
    "to local text files; no online payment is collected."
)
