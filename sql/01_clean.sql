-- 01_clean.sql
-- Builds a clean, de-duplicated table of product sales by known customers.
-- Written for SQLite; the logic ports directly to MySQL or SQL Server
-- (swap strftime/julianday for DATE_FORMAT/DATEDIFF or FORMAT/DATEDIFF).

DROP TABLE IF EXISTS cancellations;
DROP TABLE IF EXISTS transactions_clean;

-- Cancelled lines: used to drop purchases that were fully reversed later
-- (e.g. one customer bought and then cancelled 80,995 units of a single item).
CREATE TABLE cancellations AS
SELECT DISTINCT CAST(CustomerID AS INTEGER) AS CustomerID, StockCode, -Quantity AS Quantity, InvoiceDate
FROM transactions_raw
WHERE Invoice LIKE 'C%' AND CustomerID IS NOT NULL AND Quantity < 0;
CREATE INDEX ix_cancel ON cancellations (CustomerID, StockCode, Quantity);

CREATE TABLE transactions_clean AS
SELECT DISTINCT                                   -- the two source sheets overlap 1-9 Dec 2010 and the
    Invoice,                                      -- file has other exact duplicate rows: keep one copy
    StockCode,
    Description,
    Quantity,
    Price,
    Quantity * Price            AS Revenue,
    InvoiceDate,
    CAST(CustomerID AS INTEGER) AS CustomerID,
    Country
FROM transactions_raw
WHERE CustomerID IS NOT NULL                      -- RFM needs a known customer
  AND Invoice NOT LIKE 'C%'                       -- cancellations (analysed separately)
  AND Invoice NOT LIKE 'A%'                       -- bad-debt adjustments
  AND Quantity > 0
  AND Price > 0
  AND UPPER(StockCode) NOT IN ('POST', 'DOT', 'M', 'C2', 'D', 'S', 'BANK CHARGES',
                               'ADJUST', 'ADJUST2', 'AMAZONFEE', 'PADS', 'CRUK', 'B')
  AND StockCode NOT LIKE 'TEST%'
  AND StockCode NOT LIKE 'gift%'                  -- postage, fees, adjustments, vouchers, tests
  AND NOT EXISTS (                                -- purchase reversed by a matching cancellation
        SELECT 1 FROM cancellations k
        WHERE k.CustomerID = CAST(transactions_raw.CustomerID AS INTEGER)
          AND k.StockCode  = transactions_raw.StockCode
          AND k.Quantity   = transactions_raw.Quantity
          AND k.InvoiceDate >= transactions_raw.InvoiceDate);

CREATE INDEX ix_clean_customer ON transactions_clean (CustomerID);
CREATE INDEX ix_clean_date     ON transactions_clean (InvoiceDate);
