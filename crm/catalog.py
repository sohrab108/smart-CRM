import json
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, StringConstraints, ValidationError

from .auth import SALES, tenant
from .db import audit
from .files import InvalidFile, spreadsheet
from .knowledge import read_upload

router = APIRouter(prefix="/api/stores/{workspace}")
FIELDS = "id,sku,name,description,category,price::text,currency,stock,active,attributes,updated_at"
CORE = ("sku", "name", "price", "currency", "stock")
MAPPABLE = (*CORE, "description", "category", "active", "external_id", "brand", "variant",
            "color", "size", "specifications", "image_url", "product_url", "warranty", "shipping")
ATTRIBUTES = set(MAPPABLE) - set(CORE) - {"description", "category", "active"}


class Product(BaseModel):
    sku: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    description: Annotated[str, StringConstraints(max_length=4000)] = ""
    category: Annotated[str, StringConstraints(max_length=100)] = ""
    price: Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=4)]
    currency: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]
    stock: Annotated[int, Field(ge=0, le=2147483647)]
    active: bool = True
    attributes: Annotated[dict[str, Annotated[str, StringConstraints(max_length=1000)]], Field(max_length=15)] = {}


def args(data):
    return (data.sku, data.name, data.description, data.category, data.price,
            data.currency, data.stock, data.active, Jsonb(data.attributes))


def product_search(conn, query, offset=0, limit=50, active=False):
    # Escape literal wildcard characters so a merchant's SKU can be searched exactly.
    contains = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    return conn.execute(
        f"""SELECT {FIELDS} FROM products
            WHERE (NOT %s OR active) AND (sku ILIKE %s OR name ILIKE %s OR category ILIKE %s)
            ORDER BY (lower(sku)=lower(%s)) DESC,sku,id LIMIT %s OFFSET %s""",
        (active,contains,contains,contains,query,limit,offset),
    ).fetchall()


@router.get("/products")
def products(request: Request, workspace: UUID, q: Annotated[str, Query(max_length=200)] = "",
             offset: Annotated[int, Query(ge=0, le=10000)] = 0):
    with tenant(request, workspace) as (conn, _):
        return product_search(conn, q, offset)


@router.post("/products", status_code=201)
def create_product(data: Product, request: Request, workspace: UUID):
    try:
        with tenant(request, workspace, SALES) as (conn, actor):
            row = conn.execute(
                f"""INSERT INTO products(sku,name,description,category,price,currency,stock,active,attributes)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING {FIELDS}""", args(data),
            ).fetchone()
            audit(conn, actor, "product.create", row["id"])
            return row
    except UniqueViolation:
        raise HTTPException(409, "A product with this SKU already exists") from None


@router.put("/products/{product_id}")
def update_product(data: Product, request: Request, workspace: UUID, product_id: UUID):
    try:
        with tenant(request, workspace, SALES) as (conn, actor):
            row = conn.execute(
                f"""UPDATE products SET sku=%s,name=%s,description=%s,category=%s,price=%s,
                    currency=%s,stock=%s,active=%s,attributes=%s,updated_at=now() WHERE id=%s
                    RETURNING {FIELDS}""", (*args(data), product_id),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Product not found")
            audit(conn, actor, "product.update", product_id)
            return row
    except UniqueViolation:
        raise HTTPException(409, "A product with this SKU already exists") from None


@router.delete("/products/{product_id}")
def archive_product(request: Request, workspace: UUID, product_id: UUID):
    with tenant(request, workspace, SALES) as (conn, actor):
        row = conn.execute(
            "UPDATE products SET active=false,updated_at=now() WHERE id=%s RETURNING id", (product_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Product not found")
        audit(conn, actor, "product.archive", product_id)
        return {"archived": True}


def read_sheet(file, request):
    name, kind, raw = read_upload(file, request)
    try:
        rows = spreadsheet(raw, kind)
    except InvalidFile as error:
        raise HTTPException(422, str(error)) from None
    headers = rows[0]
    if not headers or any(not value for value in headers) or len(set(headers)) != len(headers):
        raise HTTPException(422, "Use unique, non-empty column headers")
    return name, headers, rows[1:]


@router.post("/imports/columns")
def columns(request: Request, workspace: UUID, file: Annotated[UploadFile, File()]):
    with tenant(request, workspace, SALES):
        pass
    _, headers, _ = read_sheet(file, request)
    return {"headers": headers, "fields": MAPPABLE, "required": CORE}


def validate_rows(headers, raw, mapping):
    if (not isinstance(mapping, dict) or not set(CORE).issubset(mapping)
            or any(key not in MAPPABLE or not isinstance(col, str) or col not in headers
                   for key, col in mapping.items()) or len(set(mapping.values())) != len(mapping)):
        raise HTTPException(422, "Map each required field to a distinct spreadsheet column")
    indices = {field: headers.index(column) for field, column in mapping.items()}
    errors, rows, seen = [], [], set()
    for index, row in enumerate(raw, 2):
        if not any(row):
            continue
        values = {field: row[pos] if pos < len(row) else "" for field,pos in indices.items()}
        if len(row) > len(headers) and any(row[len(headers):]):
            errors.append({"row": index, "message": "Data appears outside the mapped header range"})
            continue
        values["attributes"] = {key: values.pop(key) for key in list(values) if key in ATTRIBUTES}
        if not values.get("active"):
            values.pop("active", None)
        try:
            record = Product.model_validate(values)
        except ValidationError as error:
            errors.append({"row": index, "message": "Invalid fields: " + ", ".join(
                ".".join(str(part) for part in item["loc"]) for item in error.errors()
            )})
            continue
        if record.sku in seen:
            errors.append({"row": index, "message": "Duplicate SKU in the uploaded file"})
            continue
        seen.add(record.sku)
        rows.append(record.model_dump(mode="json"))
    return rows, errors


@router.post("/imports", status_code=201)
def preview(request: Request, workspace: UUID, file: Annotated[UploadFile, File()],
            mapping_json: Annotated[str, Form(max_length=10000)],
            allow_partial: Annotated[bool, Form()] = False):
    with tenant(request, workspace, SALES):
        pass
    try:
        mapping = json.loads(mapping_json)
    except ValueError:
        raise HTTPException(422, "Invalid column mapping") from None
    name, headers, raw = read_sheet(file, request)
    rows, errors = validate_rows(headers, raw, mapping)
    with tenant(request, workspace, SALES) as (conn, actor):
        data = {"rows": rows, "errors": errors, "allow_partial": allow_partial}
        result = conn.execute(
            """INSERT INTO imports(filename,mapping,preview,state) VALUES (%s,%s,%s,'preview')
               RETURNING id,filename,state""", (name, Jsonb(mapping), Jsonb(data)),
        ).fetchone()
        audit(conn, actor, "import.preview", result["id"])
    return {**result, "rows": rows[:20], "valid_count": len(rows), "errors": errors,
            "confirmable": bool(rows) and (not errors or allow_partial)}


@router.get("/imports")
def import_history(request: Request, workspace: UUID):
    with tenant(request, workspace) as (conn, _):
        return conn.execute(
            """SELECT id,filename,state,created_at,applied_at,jsonb_array_length(preview->'rows') AS valid_count,
               jsonb_array_length(preview->'errors') AS invalid_count
               FROM imports ORDER BY created_at DESC,id LIMIT 50"""
        ).fetchall()


@router.post("/imports/{import_id}/confirm")
def confirm(request: Request, workspace: UUID, import_id: UUID):
    with tenant(request, workspace, SALES) as (conn, actor):
        job = conn.execute("SELECT state,preview FROM imports WHERE id=%s FOR UPDATE", (import_id,)).fetchone()
        if not job:
            raise HTTPException(404, "Import not found")
        data = job["preview"]
        if job["state"] == "applied":
            return {"state": "applied", "imported": len(data["rows"])}
        if not data["rows"] or (data["errors"] and not data["allow_partial"]):
            raise HTTPException(409, "Fix validation errors or explicitly enable partial import")
        with conn.cursor() as cursor:
            # Use stable SKU order when two imports overlap.
            cursor.executemany(
                """INSERT INTO products(sku,name,description,category,price,currency,stock,active,attributes)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (tenant_id,sku) DO UPDATE SET name=excluded.name,
                    description=excluded.description,category=excluded.category,price=excluded.price,
                    currency=excluded.currency,stock=excluded.stock,active=excluded.active,
                    attributes=excluded.attributes,updated_at=now()""",
                [args(Product.model_validate(row)) for row in sorted(data["rows"], key=lambda row: row["sku"])],
            )
        conn.execute("UPDATE imports SET state='applied',applied_at=now() WHERE id=%s", (import_id,))
        audit(conn, actor, "import.apply", import_id)
        return {"state": "applied", "imported": len(data["rows"])}
