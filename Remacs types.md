<!-- markdown-toc start - Don't edit this section. Run M-x markdown-toc-refresh-toc -->
**Table of Contents**

- [ExternalPtr](#externalptr)
- [LispBuffer](#lispbuffer)
    - [LispBufferOrName](#lispbufferorname)
    - [LispBufferOrCurrent](#lispbufferorcurrent)
- [LispWindow](#lispwindow)
    - [LispWindowOrSelected](#lispwindoworselected)
    - [LispWindowLiveOrSelected](#lispwindowliveorselected)
    - [LispWindowValidOrSelected](#lispwindowvalidorselected)

<!-- markdown-toc end -->

# ExternalPtr

``` rust
pub struct ExternalPtr<T>(*mut T);
```

``` rust
pub type LispBufferRef = ExternalPtr<Lisp_Buffer>;
```

``` rust
impl<T> PartialEq for ExternalPtr<T> {
    fn eq(&self, other: &ExternalPtr<T>) -> bool {
        self.as_ptr() == other.as_ptr()
    }
}
```

# LispBuffer

## LispBufferOrName

``` rust
#[derive(Clone, Copy, PartialEq, Eq)]
pub enum LispBufferOrName {
    Buffer(LispObject),
    Name(LispObject),
}
```

``` rust
#[lisp_fn]
pub fn get_buffer(buffer_or_name: LispObject) -> LispObject {
    if buffer_or_name.is_buffer() {
        buffer_or_name
    } else {
        buffer_or_name.as_string_or_error();
        cdr(assoc_ignore_text_properties(buffer_or_name, unsafe {
            Vbuffer_alist
        }))
    }
}
```

``` rust
#[lisp_fn]
pub fn get_buffer(buffer_or_name: LispBufferOrName) -> Option<LispBufferRef> {
    buffer_or_name.into()
}
```

## LispBufferOrCurrent


``` rust
pub struct LispBufferOrCurrent(LispBufferRef);
```

``` rust
#[lisp_fn(min = "0")]
pub fn buffer_file_name(buffer: LispObject) -> LispObject {
    let buf = if buffer.is_nil() {
        ThreadState::current_buffer()
    } else {
        buffer.as_buffer_or_error()
    };

    buf.filename_
}
```

``` rust
#[lisp_fn(min = "0")]
pub fn buffer_file_name(buffer: LispBufferOrCurrent) -> LispObject {
    let buf = buffer.unwrap();

    buf.filename_
}
```

# LispWindow
## LispWindowOrSelected

``` rust
pub struct LispWindowOrSelected(LispObject);
```

## LispWindowLiveOrSelected

``` rust
pub struct LispWindowLiveOrSelected(LispWindowRef);
```

## LispWindowValidOrSelected


``` rust
pub struct LispWindowValidOrSelected(LispWindowRef);
```
