# Intro

This file contains frequently used C functions and macros and their counterparts in rust.

# Numbers

`XINT(num)` -> `num.as_fixnum_or_error()`

`XFASTINT(num)` -> `num.as_natnum_or_error()`

`XSETINT(num)` -> `LispObject::from_fixnum(num)`

`XSETFASTINT(num)` -> `LispObject::from_natnum(num)`

`CHECK_NUMBER_COERCE_MARKER(x)` -> `x.as_fixnum_coerce_marker_or_error()`

# Windows

`WINDOW_LEAF_P(window)` -> `window.is_live()`

`WINDOW_VALID_P(window)` -> `window.is_valid()`
