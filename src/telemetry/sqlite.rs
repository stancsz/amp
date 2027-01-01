//! Minimal system SQLite interface. No shell, extensions or runtime language dependency.
use crate::config::Result;
use std::{
    ffi::{CStr, CString, c_char, c_int, c_void},
    path::Path,
    ptr,
};

type Handle = *mut c_void;
#[cfg_attr(windows, link(name = "winsqlite3"))]
#[cfg_attr(not(windows), link(name = "sqlite3"))]
unsafe extern "C" {
    fn sqlite3_open(path: *const c_char, db: *mut Handle) -> c_int;
    fn sqlite3_close(db: Handle) -> c_int;
    fn sqlite3_busy_timeout(db: Handle, ms: c_int) -> c_int;
    fn sqlite3_prepare_v2(
        db: Handle,
        sql: *const c_char,
        len: c_int,
        stmt: *mut Handle,
        tail: *mut *const c_char,
    ) -> c_int;
    fn sqlite3_bind_text(
        stmt: Handle,
        i: c_int,
        text: *const c_char,
        len: c_int,
        free: Option<unsafe extern "C" fn(Handle)>,
    ) -> c_int;
    fn sqlite3_step(stmt: Handle) -> c_int;
    fn sqlite3_column_count(stmt: Handle) -> c_int;
    fn sqlite3_column_text(stmt: Handle, i: c_int) -> *const c_char;
    fn sqlite3_finalize(stmt: Handle) -> c_int;
    fn sqlite3_last_insert_rowid(db: Handle) -> i64;
    fn sqlite3_changes(db: Handle) -> c_int;
}

pub(super) struct Database(Handle);
struct Statement(Handle);
impl Drop for Database {
    fn drop(&mut self) {
        unsafe {
            sqlite3_close(self.0);
        }
    }
}
impl Drop for Statement {
    fn drop(&mut self) {
        unsafe {
            sqlite3_finalize(self.0);
        }
    }
}

impl Database {
    pub(super) fn open(path: &Path) -> Result<Self> {
        let path =
            CString::new(path.to_str().ok_or("invalid_path")?).map_err(|_| "invalid_path")?;
        let mut db = Self(ptr::null_mut());
        // SQLite permits closing a null or partially opened handle on error.
        unsafe {
            if sqlite3_open(path.as_ptr(), &mut db.0) != 0 || sqlite3_busy_timeout(db.0, 3000) != 0
            {
                return Err("telemetry_unavailable");
            }
        }
        Ok(db)
    }
    pub(super) fn last_id(&self) -> i64 {
        unsafe { sqlite3_last_insert_rowid(self.0) }
    }
    pub(super) fn changes(&self) -> i32 {
        unsafe { sqlite3_changes(self.0) }
    }

    pub(super) fn query(&self, sql: &'static CStr, params: &[&str]) -> Result<Vec<Vec<String>>> {
        let mut stmt = Statement(ptr::null_mut());
        let mut rows = Vec::new();
        // Bound UTF-8 slices live until the statement is finalized on every return.
        // Copy each non-null SQLite string before stepping again.
        unsafe {
            if sqlite3_prepare_v2(self.0, sql.as_ptr(), -1, &mut stmt.0, ptr::null_mut()) != 0 {
                return Err("telemetry_schema_error");
            }
            for (i, s) in params.iter().enumerate() {
                if sqlite3_bind_text(
                    stmt.0,
                    i as i32 + 1,
                    s.as_ptr().cast(),
                    s.len() as i32,
                    None,
                ) != 0
                {
                    return Err("telemetry_bind_error");
                }
            }
            loop {
                match sqlite3_step(stmt.0) {
                    101 => return Ok(rows), // SQLITE_DONE
                    100 => {
                        // SQLITE_ROW
                        let mut row = Vec::new();
                        for i in 0..sqlite3_column_count(stmt.0) {
                            let p = sqlite3_column_text(stmt.0, i);
                            if p.is_null() {
                                return Err("invalid_telemetry_row");
                            }
                            row.push(CStr::from_ptr(p).to_string_lossy().into_owned());
                        }
                        rows.push(row);
                    }
                    _ => return Err("telemetry_query_failed"),
                }
            }
        }
    }
}
