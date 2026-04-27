from __future__ import annotations

from io import BytesIO

import pandas as pd
from fastapi import HTTPException, UploadFile


REQUIRED_COLUMNS = {"title", "notes_on_outline_before"}


async def read_book_rows(file: UploadFile):
    filename = (file.filename or "").lower()
    raw_data = await file.read()
    buffer = BytesIO(raw_data)

    if filename.endswith(".csv"):
        dataframe = pd.read_csv(buffer)
    elif filename.endswith(".xls") or filename.endswith(".xlsx"):
        dataframe = pd.read_excel(buffer)
    else:
        raise HTTPException(status_code=400, detail="Only CSV or Excel files are supported")

    missing_columns = REQUIRED_COLUMNS - set(dataframe.columns)
    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {', '.join(sorted(missing_columns))}",
        )

    dataframe = dataframe.fillna("")
    rows = []
    for _, row in dataframe.iterrows():
        rows.append(
            {
                "title": str(row["title"]).strip(),
                "notes_on_outline_before": str(row["notes_on_outline_before"]).strip(),
            }
        )

    return rows