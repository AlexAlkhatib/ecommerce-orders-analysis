import streamlit as st
import pandas as pd
from io import BytesIO

# --------------------------------------------------
# 1. Configuration de la page
# --------------------------------------------------

st.set_page_config(
    page_title="E-commerce Orders Data Analysis",
    page_icon="🛒",
    layout="wide"
)

st.title("🛒 E-commerce Orders Data Analysis")
st.write("Tableau de bord pour analyser les commandes et les paiements.")

# --------------------------------------------------
# 2. Importation des trois fichiers Excel
# --------------------------------------------------

st.sidebar.header("📂 Importer les fichiers")

orders_file = st.sidebar.file_uploader(
    "Fichier des commandes (orders.xlsx)",
    type=["xlsx"]
)

payments_file = st.sidebar.file_uploader(
    "Fichier des paiements (order_payment.xlsx)",
    type=["xlsx"]
)

customers_file = st.sidebar.file_uploader(
    "Fichier des clients (customers.xlsx)",
    type=["xlsx"]
)

# On attend que les trois fichiers soient importés
if not all([orders_file, payments_file, customers_file]):
    st.info("Veuillez importer les trois fichiers Excel dans le menu à gauche.")
    st.stop()

# Lecture des fichiers Excel
try:
    orders_data = pd.read_excel(orders_file)
    payments_data = pd.read_excel(payments_file)
    customers_data = pd.read_excel(customers_file)
except Exception as e:
    st.error(f"Erreur lors de la lecture des fichiers : {e}")
    st.stop()

# --------------------------------------------------
# 3. Vérification des colonnes nécessaires
# --------------------------------------------------

required_orders = [
    "order_id",
    "customer_id",
    "order_status",
    "order_purchase_timestamp"
]

required_payments = [
    "order_id",
    "payment_type",
    "payment_value",
    "payment_installments"
]

required_customers = [
    "customer_id",
    "customer_unique_id",
    "customer_state"
]

def check_columns(data, required_columns, file_name):
    """Vérifie que les colonnes nécessaires sont présentes."""
    missing = [
        col for col in required_columns
        if col not in data.columns
    ]

    if missing:
        st.error(
            f"Colonnes manquantes dans {file_name} : "
            + ", ".join(missing)
        )
        return False

    return True


valid_files = (
    check_columns(orders_data, required_orders, "orders.xlsx")
    and check_columns(payments_data, required_payments, "order_payment.xlsx")
    and check_columns(customers_data, required_customers, "customers.xlsx")
)

if not valid_files:
    st.stop()

# --------------------------------------------------
# 4. Nettoyage des données
# --------------------------------------------------

# Remplacer les valeurs manquantes dans les commandes
orders_data = orders_data.fillna("N/A")

# Supprimer les lignes avec des valeurs manquantes dans les paiements
payments_data = payments_data.dropna()

# Supprimer les doublons
orders_data = orders_data.drop_duplicates()
payments_data = payments_data.drop_duplicates()

# Conversion des colonnes numériques et de date
payments_data["payment_value"] = pd.to_numeric(
    payments_data["payment_value"], errors="coerce"
)

payments_data["payment_installments"] = pd.to_numeric(
    payments_data["payment_installments"], errors="coerce"
)

orders_data["order_purchase_timestamp"] = pd.to_datetime(
    orders_data["order_purchase_timestamp"], errors="coerce"
)

# Supprimer les paiements dont les montants ne sont pas numériques
payments_data = payments_data.dropna(
    subset=["payment_value", "payment_installments"]
)

# --------------------------------------------------
# 5. Présentation générale des données
# --------------------------------------------------

st.header("📋 Aperçu des données")

col1, col2, col3 = st.columns(3)

col1.metric("Nombre de commandes", f"{len(orders_data):,}")
col2.metric("Nombre de paiements", f"{len(payments_data):,}")
col3.metric("Nombre de clients", f"{len(customers_data):,}")

with st.expander("Afficher les commandes"):
    st.dataframe(orders_data.head(10), use_container_width=True)

with st.expander("Afficher les paiements"):
    st.dataframe(payments_data.head(10), use_container_width=True)

with st.expander("Afficher les clients"):
    st.dataframe(customers_data.head(10), use_container_width=True)

# --------------------------------------------------
# 6. Filtrage des données
# --------------------------------------------------

st.header("🔎 Analyse des données filtrées")

# Commandes avec le statut invoiced
invoiced_orders_data = orders_data[
    orders_data["order_status"] == "invoiced"
].reset_index(drop=True)

# Paiements par carte bancaire supérieurs à 1000
credit_card_payments_data = payments_data[
    (payments_data["payment_type"] == "credit_card")
    & (payments_data["payment_value"] > 1000)
]

# Clients de l'État SP
customers_data_state = customers_data[
    customers_data["customer_state"] == "SP"
]

col1, col2, col3 = st.columns(3)

col1.metric("Commandes facturées", f"{len(invoiced_orders_data):,}")
col2.metric("Paiements carte > 1000", f"{len(credit_card_payments_data):,}")
col3.metric("Clients de l'État SP", f"{len(customers_data_state):,}")

with st.expander("Voir les commandes facturées"):
    st.dataframe(invoiced_orders_data, use_container_width=True)

with st.expander("Voir les paiements par carte > 1000"):
    st.dataframe(credit_card_payments_data, use_container_width=True)

with st.expander("Voir les clients de l'État SP"):
    st.dataframe(customers_data_state, use_container_width=True)

# --------------------------------------------------
# 7. Fusion des trois DataFrames
# --------------------------------------------------

st.header("🔗 Fusion des données")

# Fusion des commandes avec les paiements
merged_data = pd.merge(
    orders_data,
    payments_data,
    on="order_id"
)

# Fusion avec les données des clients
joined_data = pd.merge(
    merged_data,
    customers_data,
    on="customer_id"
)

# Conversion de la date pour les analyses temporelles
joined_data["order_purchase_timestamp"] = pd.to_datetime(
    joined_data["order_purchase_timestamp"],
    errors="coerce"
)

# Supprimer les lignes sans date valide pour les graphiques temporels
joined_data = joined_data.dropna(
    subset=["order_purchase_timestamp"]
)

if joined_data.empty:
    st.warning("Aucune donnée disponible après la fusion des fichiers.")
    st.stop()

st.metric("Nombre de lignes après fusion", f"{len(joined_data):,}")

with st.expander("Afficher les données fusionnées"):
    st.dataframe(joined_data.head(20), use_container_width=True)

# --------------------------------------------------
# 8. Préparation des données temporelles
# --------------------------------------------------

# Création des colonnes mois, semaine et année
joined_data["month_year"] = (
    joined_data["order_purchase_timestamp"].dt.to_period("M").astype(str)
)

joined_data["week_year"] = (
    joined_data["order_purchase_timestamp"].dt.to_period("W").astype(str)
)

joined_data["year"] = (
    joined_data["order_purchase_timestamp"].dt.to_period("Y").astype(str)
)

# --------------------------------------------------
# 9. Évolution des paiements par mois
# --------------------------------------------------

st.header("📈 Payment Value by Month and Year")

grouped_data = (
    joined_data.groupby("month_year", as_index=False)["payment_value"]
    .sum()
)

grouped_data = grouped_data.sort_values("month_year")

st.line_chart(
    grouped_data,
    x="month_year",
    y="payment_value"
)

# --------------------------------------------------
# 10. Paiements et nombre de mensualités par client
# --------------------------------------------------

st.header("👥 Payment Value vs Installments by Customer")

scatter_df = (
    joined_data.groupby("customer_unique_id")
    .agg({
        "payment_value": "sum",
        "payment_installments": "sum"
    })
    .reset_index()
)

st.scatter_chart(
    scatter_df,
    x="payment_value",
    y="payment_installments"
)

# --------------------------------------------------
# 11. Paiements par type et par mois
# --------------------------------------------------

st.header("💳 Payment per Payment Type by Month")

bar_chart_df = (
    joined_data.groupby(
        ["payment_type", "month_year"],
        as_index=False
    )["payment_value"].sum()
)

# Transformer les types de paiement en colonnes
pivot_data = bar_chart_df.pivot(
    index="month_year",
    columns="payment_type",
    values="payment_value"
).fillna(0)

pivot_data = pivot_data.sort_index()

# Afficher un graphique en barres empilées
st.bar_chart(pivot_data, stack=True)

# --------------------------------------------------
# 12. Box Plot : distribution des paiements
# --------------------------------------------------

import matplotlib.pyplot as plt

st.header("📊 Payment Value Distribution by Payment Type")

# Définir les types de paiement
payment_types = [
    "credit_card",
    "boleto",
    "voucher",
    "debit_card"
]

# Préparer les montants pour chaque type de paiement
boxplot_data = [
    joined_data.loc[
        joined_data["payment_type"] == payment_type,
        "payment_value"
    ].dropna()
    for payment_type in payment_types
]

# Créer le graphique
fig, ax = plt.subplots(figsize=(9, 5))

ax.boxplot(
    boxplot_data,
    labels=["Credit Card", "Boleto", "Voucher", "Debit Card"]
)

ax.set_xlabel("Payment Type")
ax.set_ylabel("Payment Value")
ax.set_title("Payment Value Ranges by Payment Type")

plt.tight_layout()

# Afficher dans Streamlit
st.pyplot(fig)

plt.close(fig)

# --------------------------------------------------
# 13. Exportation des résultats Excel
# --------------------------------------------------

st.header("📥 Télécharger les résultats")

output = BytesIO()

with pd.ExcelWriter(output, engine="openpyxl") as writer:

    orders_data.to_excel(
        writer,
        sheet_name="Clean Orders",
        index=False
    )

    payments_data.to_excel(
        writer,
        sheet_name="Clean Payments",
        index=False
    )

    customers_data_state.to_excel(
        writer,
        sheet_name="Customers SP",
        index=False
    )

    invoiced_orders_data.to_excel(
        writer,
        sheet_name="Invoiced Orders",
        index=False
    )

    credit_card_payments_data.to_excel(
        writer,
        sheet_name="Credit Card Payments",
        index=False
    )

    joined_data.to_excel(
        writer,
        sheet_name="Merged Data",
        index=False
    )

    grouped_data.to_excel(
        writer,
        sheet_name="Monthly Payments",
        index=False
    )

    scatter_df.to_excel(
        writer,
        sheet_name="Customer Analysis",
        index=False
    )

st.download_button(
    label="📥 Télécharger les analyses Excel",
    data=output.getvalue(),
    file_name="ecommerce_orders_analysis.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.success("Analyse terminée avec succès !")