from pathlib import Path
import argparse

from neo4j.exceptions import Neo4jError

from app.config import settings
from app.data_pipeline.preprocess import load_csv
from app.services.neo4j_service import Neo4jService


CONSTRAINTS = [
    "CREATE CONSTRAINT order_id_unique IF NOT EXISTS FOR (o:Order) REQUIRE o.orderId IS UNIQUE",
    "CREATE CONSTRAINT category_name_unique IF NOT EXISTS FOR (c:ProductCategory) REQUIRE c.name IS UNIQUE",
    "CREATE CONSTRAINT payment_name_unique IF NOT EXISTS FOR (p:PaymentMethod) REQUIRE p.name IS UNIQUE",
    "CREATE CONSTRAINT shipping_name_unique IF NOT EXISTS FOR (s:ShippingOption) REQUIRE s.name IS UNIQUE",
    "CREATE CONSTRAINT status_name_unique IF NOT EXISTS FOR (s:OrderStatus) REQUIRE s.name IS UNIQUE",
]


ORDER_QUERY = """
UNWIND $rows AS row
MERGE (o:Order {orderId: row.orderId})
SET o += row
WITH o, row
FOREACH (_ IN CASE WHEN row.city IS NULL THEN [] ELSE [1] END |
  MERGE (r:Region {regionKey: coalesce(row.city, '') + '|' + coalesce(row.province, '')})
  SET r.city = row.city, r.province = row.province
  MERGE (o)-[:SHIPPED_TO]->(r)
)
FOREACH (_ IN CASE WHEN row.paymentMethod IS NULL THEN [] ELSE [1] END |
  MERGE (p:PaymentMethod {name: row.paymentMethod})
  MERGE (o)-[:PAID_USING]->(p)
)
FOREACH (_ IN CASE WHEN row.shippingOption IS NULL THEN [] ELSE [1] END |
  MERGE (s:ShippingOption {name: row.shippingOption})
  MERGE (o)-[:USES_SHIPPING]->(s)
)
FOREACH (_ IN CASE WHEN row.normalizedStatus IS NULL THEN [] ELSE [1] END |
  MERGE (s:OrderStatus {name: row.normalizedStatus})
  MERGE (o)-[:HAS_STATUS]->(s)
)
FOREACH (category IN row.categories |
  MERGE (c:ProductCategory {name: category})
  MERGE (o)-[:CONTAINS_CATEGORY]->(c)
)
FOREACH (_ IN CASE WHEN row.createdAt IS NULL THEN [] ELSE [1] END |
  MERGE (m:Month {key: substring(row.createdAt, 0, 7)})
  SET m.year = toInteger(substring(row.createdAt, 0, 4)),
      m.month = toInteger(substring(row.createdAt, 5, 2))
  MERGE (o)-[:CREATED_IN]->(m)
)
"""


def import_csv(csv_path: str | Path, batch_size: int = 500) -> int:
    neo4j = Neo4jService()
    if not neo4j.verify():
        neo4j.close()
        raise RuntimeError("Tidak dapat terhubung ke Neo4j")

    try:
        for constraint in CONSTRAINTS:
            neo4j.execute_write(constraint)

        neo4j.execute_write(
            "CREATE CONSTRAINT region_key_unique IF NOT EXISTS "
            "FOR (r:Region) REQUIRE r.regionKey IS UNIQUE"
        )

        rows = load_csv(csv_path)
        for start in range(0, len(rows), batch_size):
            batch = rows[start:start + batch_size]
            neo4j.execute_write(ORDER_QUERY, {"rows": batch})
        return len(rows)
    finally:
        neo4j.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        default=str(Path(__file__).resolve().parents[2] / "all_months_clean.csv"),
    )
    args = parser.parse_args()
    count = import_csv(args.csv)
    print(f"Berhasil mengimpor {count} transaksi")


if __name__ == "__main__":
    main()
