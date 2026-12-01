# Data dictionary: IBM Telco Customer Churn (cleaned)

- **Source:** IBM sample dataset "Telco Customer Churn" (fictional telecom company), from Hugging Face `scikit-learn/churn-prediction`, licence CC-BY-4.0.
- **Unit of observation:** one row per customer; 7,043 rows.
- **File:** `clean.csv` (20 columns). Produced from the raw file by a cleaning script; changes listed under Notes.
- **Removed in cleaning:** `customerID` (identifier).
- **Time frame:** a single snapshot. `Churn` refers to the last month; all other columns describe the customer's account at that time.

| Column | Type | Coding / values | Meaning | Units |
|---|---|---|---|---|
| gender | category | Male / Female | Customer's gender | – |
| SeniorCitizen | integer | **0 / 1** (1 = yes; unlike the Yes/No columns) | Whether the customer is a senior citizen (65 or older) | – |
| Partner | category | Yes / No | Whether the customer has a partner (spouse) | – |
| Dependents | category | Yes / No | Whether the customer has dependents (e.g. children) living with them | – |
| tenure | integer | 0 – 72 | Number of months the customer has been with the company | months |
| PhoneService | category | Yes / No | Whether the customer subscribes to home phone service | – |
| MultipleLines | category | Yes / No / No phone service | Whether the customer has more than one phone line | – |
| InternetService | category | DSL / Fiber optic / No | Type of internet service subscribed to, if any | – |
| OnlineSecurity | category | Yes / No / No internet service | Whether the customer subscribes to the add-on online security service | – |
| OnlineBackup | category | Yes / No / No internet service | Whether the customer subscribes to the add-on online backup service | – |
| DeviceProtection | category | Yes / No / No internet service | Whether the customer subscribes to the add-on device protection plan for internet equipment | – |
| TechSupport | category | Yes / No / No internet service | Whether the customer subscribes to the add-on technical support plan | – |
| StreamingTV | category | Yes / No / No internet service | Whether the customer uses the internet service to stream TV from a third-party provider | – |
| StreamingMovies | category | Yes / No / No internet service | Whether the customer uses the internet service to stream movies from a third-party provider | – |
| Contract | category | Month-to-month / One year / Two year | Customer's current contract type | – |
| PaperlessBilling | category | Yes / No | Whether the customer has chosen paperless (electronic) billing | – |
| PaymentMethod | category | Electronic check / Mailed check / Bank transfer (automatic) / Credit card (automatic) | How the customer pays the bill | – |
| MonthlyCharges | float | ≥ 0 | Customer's current total monthly charge for all their services | currency units per month (currency not stated in the source; the IBM documentation implies US dollars) |
| TotalCharges | float | ≥ 0 | Total amount charged to the customer over their tenure (to the end of the snapshot) | currency units (same as MonthlyCharges) |
| Churn | category | Yes / No | Whether the customer left the company within the last month | – |

## Notes

- **Service columns.** "No internet service" / "No phone service" are separate values, not missing data: the customer cannot have that add-on because they do not have the base service. Each add-on value is therefore tied to `InternetService` (or `PhoneService` for `MultipleLines`).
- **TotalCharges.** Stored as text in the raw file. 11 customers had a blank value; all have `tenure` = 0 (not yet billed), and cleaning set them to 0. No other value needed changing.
- **Duplicates.** 22 rows are identical to another row once the ID is removed. They are kept: without the ID, customers with identical profiles cannot be told apart from true duplicates.
- **TotalCharges need not equal tenure × MonthlyCharges:** MonthlyCharges is the current charge, while prices and services may have changed over the customer's tenure.
- **Fictional data.** The customers and the company are simulated; no person can be identified.
