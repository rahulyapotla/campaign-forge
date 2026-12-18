import pandas as pd


class ProductCatalog:

    def __init__(self, file_path: str):
        self.df = pd.read_excel(file_path)
        self.df = self.df.dropna(how="all")
        self.df.columns = self.df.columns.str.strip()
        self.df = self.df.astype(object).where(pd.notna(self.df), None)

    def get_all_products(self) -> list[dict]:
        return self.df.to_dict(orient="records")

    def get_columns(self) -> list[str]:
        return self.df.columns.tolist()

    def get_product_candidates(self) -> list[dict]:
        return self.df[["sku", "product_name"]].to_dict(orient="records")

    def get_product_by_sku(self, sku: str) -> dict:
        matches = self.df[self.df["sku"] == sku]

        if len(matches) != 1:
            raise ValueError(f"Expected exactly one product for SKU: {sku}")

        return matches.iloc[0].to_dict()