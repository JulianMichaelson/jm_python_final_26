# Julian's Pizza! — Agentic Usability Audit

## Executive summary

This audit examined the existing Streamlit pizza-ordering flow, simulated seven customer perspectives, exercised the application in a browser, and implemented focused improvements without replacing the existing menu or checkout model.

The most important improvements are:

1. **Clearer validation:** name, phone, and delivery-address problems are reported separately. Invalid phone text is stopped before the review step.
2. **More useful family orders:** customers can order up to 20 of the selected pizza, drink, or side, and quantities carry through the summary, receipt, and saved order.
3. **Fewer surprises:** the ordering screen explains that pizzas use preset styles and custom toppings are not currently available.

The existing choices, pickup/delivery flow, review-before-confirmation step, sample pricing, and no-payment behavior remain in place.

## Scope and method

- Reviewed the Streamlit app and its relationship to the existing console ordering code.
- Walked through the ordering UI from the perspective of each persona below.
- Used browser interaction against local Streamlit instances. A separate isolated copy was used for the synthetic confirmed order; the project's real order/customer files and the deployed app were not used for that test.
- Captured before-and-after screenshots of the local app.
- Tested phone validation, delivery-field validation, quantity calculations, review, confirmation, and saved order content.

**Important:** these are AI-simulated personas and usability walkthroughs, not interviews or research with real customers. Results are useful design hypotheses, not evidence of actual customer preferences.

## Persona gallery and simulated walkthroughs

### 1. Ethan Parker — The First-Time Customer

- **Background:** 19, new to ordering through a pizza website.
- **Goal:** Place a first order without help.
- **Expects:** Simple instructions, obvious controls, and a clear way to finish.
- **Pain points:** Doesn't know where to begin; menu options may be unclear; unsure when an order is final.
- **Walkthrough:** Followed the numbered sections from customer details through menu choices and pickup/delivery. The hero, numbered steps, visible summary, and explicit **Review order** action make the path easier to follow. The extra review-and-confirm step is retained intentionally so an order is not placed accidentally.

### 2. Olivia Bennett — The Busy Professional

- **Background:** 32, prioritizes a fast dinner order after work.
- **Goal:** Choose a meal and complete checkout quickly.
- **Expects:** Predictable navigation, visible prices, and few unnecessary steps.
- **Pain points:** Too many steps; difficulty finding prices; re-entering information.
- **Walkthrough:** Changed selections while watching the live order summary and total. Keeping choices and estimated prices together avoids a separate menu-pricing lookup. The existing review stage remains a deliberate safety check; customer accounts and saved-profile autofill were not added.

### 3. Marcus Reynolds — The Pizza Enthusiast

- **Background:** 25, wants detailed control over pizza ingredients.
- **Goal:** Make a pizza that matches a personal preference.
- **Expects:** Multiple pizza choices, toppings, and clear customization pricing.
- **Pain points:** Limited customization; unclear pizza descriptions; uncertain price changes.
- **Walkthrough:** Inspected the pizza and crust selectors and the preset notice. The notice now sets expectations before selection. Custom toppings and multiple pizza styles in one order are not supported by the existing fixed-choice model, so they were not introduced as part of this usability pass.

### 4. Sophia Martinez — The Budget-Conscious Customer

- **Background:** 28, weighs menu choices against the total cost.
- **Goal:** Get a satisfying meal at a known price.
- **Expects:** Transparent prices, understandable extra charges, and a useful total.
- **Pain points:** Prices may be hidden; extra costs may be unclear; final cost may be hard to check.
- **Walkthrough:** Watched the order summary update from a $20.48 pickup estimate to $23.97 when delivery was selected. The $3.49 delivery fee is a separate line item. The app explicitly says prices are samples, tax is not calculated, and payment is not collected.

### 5. Robert Thompson — The Technology Novice

- **Background:** 61, less comfortable with unfamiliar web controls.
- **Goal:** Place an order without struggling with the interface.
- **Expects:** Readable labels, uncomplicated choices, and clear confirmation.
- **Pain points:** Small or hard-to-read text; unclear dropdowns/buttons; confusing confirmation.
- **Walkthrough:** Used the labeled input controls and numbered sections, then checked the order before confirmation. The existing high-contrast field styling and explicit error text help make recovery clearer. This simulated walkthrough does not replace testing with assistive technology or older users.

### 6. Jessica Williams — The Family Order Coordinator

- **Background:** 36, coordinates dinner for several people.
- **Goal:** Order pizzas, drinks, and sides for the family.
- **Expects:** A way to include more than one of an item and review everything together.
- **Pain points:** Difficulty ordering multiple items; accidental selection changes; incomplete order review.
- **Walkthrough:** Set two pizzas and two drinks, then checked quantities and delivery details at review. The itemized summary and receipt both displayed the quantities; the total was $35.46 for the tested delivery order. The app still supports one selected type per category per order rather than a cart of different pizza types.

### 7. Daniel Carter — The Power User

- **Background:** 27, experienced with online ordering.
- **Goal:** Finish an order efficiently without losing selections.
- **Expects:** Responsive controls, predictable navigation, and a concise checkout.
- **Pain points:** Unnecessary confirmation screens; slow controls; repeated selections.
- **Walkthrough:** Changed quantities and fulfillment and watched the summary update. An invalid phone was blocked before review, and delivery errors named each missing field. The review/confirmation step is retained to avoid accidental order placement; customer-information autofill and multi-order carts remain out of scope.

## Findings and implementation

### Finding 1 — Invalid phone values could reach the review step

**Before:** The order flow did not reliably distinguish missing phone input from text that was not a phone number. This could allow a customer to review an order with unusable contact information.

**Change:** Added `is_valid_phone_number()` and `validate_order()`. Phone numbers must contain 7–15 digits and may use spaces, `+`, hyphens, periods, and parentheses. The UI now lists the specific correction needed.

**Retest:** Entering `not a phone` produced “Enter a phone number with 7 to 15 digits.” and prevented review. A formatted number such as `(555) 123-4567` passed validation.

### Finding 2 — Delivery problems were not specific enough

**Before:** A customer could receive a broad checkout error without knowing which delivery details were missing.

**Change:** Validation now checks street address, city, and postal code individually when Delivery is selected. Delivery notes remain optional.

**Retest:** Submitting delivery with those fields empty showed three separate errors. The test did not proceed to order confirmation.

### Finding 3 — One-per-category selections did not cover common family quantities

**Before:** The customer selected one pizza, drink, and side, with no quantity controls.

**Change:** Added integer quantity inputs from 1 to 20 for the selected pizza, drink, and side. `order_lines()` applies each quantity to the correct unit price; the same calculation feeds the live summary, review, saved estimated total, and receipt. Missing quantity keys default to one, preserving compatibility with older in-session order dictionaries.

**Retest:** Two small pizzas, two waters, one side, and delivery were shown as:

| Line | Amount |
|---|---:|
| 2 × Small Pepperoni pizza (Thin Crust) | $19.98 |
| 2 × Water | $3.00 |
| 5 Count Hot Wings | $8.99 |
| Delivery fee | $3.49 |
| **Estimated total** | **$35.46** |

Review, receipt, and the isolated saved order all retained the quantities and delivery address.

### Finding 4 — Fixed pizza choices could be mistaken for customizable toppings

**Before:** The fixed pizza selector did not clearly explain whether toppings could be edited.

**Change:** Added a short note explaining that the available pizza styles are presets and custom toppings are not available yet.

**Retest:** The note is displayed directly under the “Build your pizza” heading, before the selectors.

## Before and after

Screenshots are full-page captures of the local app's initial ordering screen. The before image was taken from the committed baseline copy; the after image was taken from the working version containing the changes described above.

### Before

![Julian's Pizza ordering screen before the audit changes](usability_screenshots/before.png)

### After

![Julian's Pizza ordering screen after the audit changes](usability_screenshots/after.png)

## Order logic and data-flow analysis

### 1. Menu and price setup

- `load_menu()` reads the adjacent `menu_config.txt`, validates category names, duplicate categories, missing categories, and empty option lists, then builds the menu used by the selectors.
- Sample prices are stored as integer cents in `PIZZA_SIZE_PRICES`, `DRINK_PRICES`, and `SIDE_PRICES`. `dollars()` formats those amounts for display.
- Prices are explicitly marked as samples. The app does not calculate tax or collect payment.

### 2. Draft order construction

- `make_order()` renders the customer fields, fixed menu selectors, quantity controls, and pickup/delivery choice.
- It returns one order dictionary containing trimmed customer/delivery text, selected menu values, quantities, and the corresponding prices.
- Delivery address fields are included only for delivery. The optional delivery note is kept separately from the address.

### 3. Validation and review

- `validate_order()` checks required customer information, phone format, and delivery address fields.
- Invalid input is reported before the app sets the review order.
- A valid draft is held in Streamlit session state for review. The customer can edit it or explicitly confirm it.
- `order_lines()` is the shared source for line descriptions and cent-based line totals; `order_total()` sums those lines. Delivery adds the configured fee.

### 4. Confirmation and persistence

- On confirmation, `save_order()` appends a timestamped, human-readable block to `orders.txt`, including quantities, fulfillment, prices, and estimated total.
- `save_customer()` appends the customer name and phone number to `customers.txt`.
- If saving the order fails, the UI shows an error. If the order saves but saving customer details fails, the UI warns the customer rather than implying both writes succeeded.
- The receipt uses the same order-line and total helpers, reducing the chance of a mismatch between the reviewed total and displayed receipt.

### 5. Past-order deletion

- The Streamlit management screen reads order blocks and removes records only when both the customer name (case-insensitive exact match) and phone number (exact match) match, after requiring a confirmation checkbox.
- **Legacy console limitation:** `orders.py` has a separate `delete_order(customer_name)` implementation that removes every line containing the supplied name as a substring. This can match unintended records. It was not changed in this audit because the requested changes targeted the Streamlit flow; the console deletion should be tightened before relying on it.

## Validation record

| Check | Result |
|---|---|
| Invalid phone text is blocked before order review | Passed |
| Formatted 7–15 digit phone number is accepted | Passed |
| Missing street, city, and postal code get separate delivery errors | Passed |
| Quantity-aware item lines and estimated total | Passed: $35.46 for the tested case |
| Focused quantity math with non-default pizza, drink, and side quantities | Passed: $63.93 including delivery |
| Review and receipt preserve quantities, delivery, address, and total | Passed |
| Synthetic order saved with the expected quantity fields and total | Passed in the isolated test copy |
| Customer detail saved with the synthetic order | Passed in the isolated test copy |
| `git diff --check` | Passed |
| Python syntax (`ast.parse`) | Passed during implementation |

The isolated end-to-end test used the synthetic customer `Alex Test` and phone `(555) 123-4567`. Only the isolated test copy's text files were written; the application’s actual customer/order files and the deployed website were not used for this test.

## Deliberate limits and next steps

- No payment processing or tax calculation was added.
- Sample prices still need business-owner confirmation before real sales.
- Pizzas remain preset choices; custom toppings, multiple pizza styles in one order, and a multi-line cart are not implemented.
- Customer accounts, saved addresses, and persistent profiles are not implemented.
- Orders and customer details are stored in local plaintext text files. This is appropriate only for a local project/demo, not production handling of personal data. A real deployment needs an appropriately secured and durable storage design.
- The legacy console deletion issue described above remains.
- Follow-up usability work should include testing with real customers, keyboard-only navigation, screen readers, and narrow/mobile screens.

## Files changed or created

- `Final_Project/Final_Project/streamlit_app.py` — focused validation, quantity, and preset-choice clarity improvements.
- `usability_report.md` — this audit record.
- `usability_screenshots/before.png` and `usability_screenshots/after.png` — captured UI states.
