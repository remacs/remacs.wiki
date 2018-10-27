<!-- markdown-toc start - Don't edit this section. Run M-x markdown-toc-refresh-toc -->
**Table of Contents**

- [LispObject and Lisp_Object](#lispobject-and-lispobject)
- [EmacsInt and EMACS_INT](#emacsint-and-emacsint)
- [ENUM_BF and bool_bf](#enumbf-and-boolbf)
- [Lisp_Type](#lisptype)
    - [Symbols](#symbols)
    - [Misc](#misc)
    - [Integers](#integers)
    - [Strings](#strings)
    - [Vector-like](#vector-like)
        - [Vectorlike Header](#vectorlike-header)
        - [Pseudovectors](#pseudovectors)
    - [Lisp Cons](#lisp-cons)
    - [Lisp Float](#lisp-float)
- [Lisp_Misc_Type](#lispmisctype)
- [Additional remacs types](#additional-remacs-types)

<!-- markdown-toc end -->

# LispObject and Lisp_Object

`Lisp_Objects` is an integer aka `EMACS_INT` in C and `EmacsInt` in rust.
It is also used as a pointer and bitmasking is used to add extra data to the Lisp_Object. 

`LispObject` is a Rust construct that provides methods to help interact with one.

# EmacsInt and EMACS_INT

There are two types of Integers in Emacs Lisp -- Fixnums and Natnums. A fixnum
is equivalent to a i64/i32 in Rust and a natnum is u64/u32. In general, use a fixnum
unless there is a reason to use a natnum. A fixnum is represented by a `EmacsInt` and
natnum by a `EmacsUint`.

# ENUM_BF and bool_bf

Because part of Remacs is written in Rust, while the bulk of it is still in C, both the Rust and the C code must be able to call functions written in the other language. Rust makes this fairly painless; it has excellent support for C FFI.

However, manually translating function and structure declarations into Rust can be quite painful. Worse, any tiny mistake will come back to haunt you later. Crashes and weird bugs that don't make sense are a very real problem. We had several itermittant bugs that were introduced when a complicated struct was incorrectly translated into Rust, so that parts of the code were stepping on each other.

We've fixed this problem by using Bindgen to generate these bindings for us.

Aside from saving us a lot of time, Bindgen also gives us relatively nice ways to handle C enums, unions, bitfields, and variable-length structures. Emacs frequently uses these, so this is a great help.

First allow me to show you a fairly important C structure called Lisp_Symbol. This struct holds all of the information that Emacs knows about a Lisp symbol. It's got a number of bit fields as well as an internal union. Note that I've elided the comments from this declaration:

``` c
    struct Lisp_Symbol
    {
      bool_bf gcmarkbit : 1;
      ENUM_BF (symbol_redirect) redirect : 3;
      ENUM_BF (symbol_trapped_write) trapped_write : 2;
      unsigned interned : 2;
      bool_bf declared_special : 1;
      bool_bf pinned : 1;
      Lisp_Object name;
      union {
        Lisp_Object value;
        struct Lisp_Symbol *alias;
        struct Lisp_Buffer_Local_Value *blv;
        union Lisp_Fwd *fwd;
      } val;
      Lisp_Object function;
      Lisp_Object plist;
      struct Lisp_Symbol *next;
    };
```

ENUM_BF and bool_bf are C preprocessor hacks that allow the code to be compiled even when the compiler doesn't support enums or bools as bitfield types. Bindgen generates the following Rust struct:

``` rust
    #[repr(C)]
    pub struct Lisp_Symbol {
        pub _bitfield_1: __BindgenBitfieldUnit<[u8; 2usize], u8>,
        pub name: Lisp_Object,
        pub val: Lisp_Symbol__bindgen_ty_1,
        pub function: Lisp_Object,
        pub plist: Lisp_Object,
        pub next: *mut Lisp_Symbol,
    }
    #[repr(C)]
    pub union Lisp_Symbol__bindgen_ty_1 {
        pub value: Lisp_Object,
        pub alias: *mut Lisp_Symbol,
        pub blv: *mut Lisp_Buffer_Local_Value,
        pub fwd: *mut Lisp_Fwd,
        _bindgen_union_align: u64,
    }
```

As you can see, the bitfields become rather opaque; they're no longer listed in the struct. (You can, however, still see that they occupy two bytes in the struct.) Instead, Bindgen creates getter and setter methods and adds them to the impl Lisp_Symbol. I'll just show an excerpt here:

``` rust
    impl Lisp_Symbol {
        #[inline]
        pub fn gcmarkbit(&self) -> bool_bf {
            unsafe { ::std::mem::transmute(self._bitfield_1.get(0usize, 1u8) as u8) }
        }
        #[inline]
        pub fn set_gcmarkbit(&mut self, val: bool_bf) {
            unsafe {
                let val: u8 = ::std::mem::transmute(val);
                self._bitfield_1.set(0usize, 1u8, val as u64)
            }
        }
        // ---8<---
    }
```

The union is also a little more verbose than before, as it cannot be put anonymously into the rest of the struct; Rust requires that it have a proper name, and so Bindgen has generated one. It's not great, but it'll suffice.

# Lisp_Type
## Symbols
## Misc
## Integers
## Strings
## Vector-like
### Vectorlike Header

``` c
/* Header of vector-like objects.  This documents the layout constraints on
   vectors and pseudovectors (objects of PVEC_xxx subtype).  It also prevents
   compilers from being fooled by Emacs's type punning: XSETPSEUDOVECTOR
   and PSEUDOVECTORP cast their pointers to struct vectorlike_header *,
   because when two such pointers potentially alias, a compiler won't
   incorrectly reorder loads and stores to their size fields.  See
   Bug#8546.  */
struct vectorlike_header
  {
    /* The only field contains various pieces of information:
       - The MSB (ARRAY_MARK_FLAG) holds the gcmarkbit.
       - The next bit (PSEUDOVECTOR_FLAG) indicates whether this is a plain
         vector (0) or a pseudovector (1).
       - If PSEUDOVECTOR_FLAG is 0, the rest holds the size (number
         of slots) of the vector.
       - If PSEUDOVECTOR_FLAG is 1, the rest is subdivided into three fields:
    	 - a) pseudovector subtype held in PVEC_TYPE_MASK field;
    	 - b) number of Lisp_Objects slots at the beginning of the object
    	   held in PSEUDOVECTOR_SIZE_MASK field.  These objects are always
    	   traced by the GC;
    	 - c) size of the rest fields held in PSEUDOVECTOR_REST_MASK and
    	   measured in word_size units.  Rest fields may also include
    	   Lisp_Objects, but these objects usually needs some special treatment
    	   during GC.
    	 There are some exceptions.  For PVEC_FREE, b) is always zero.  For
    	 PVEC_BOOL_VECTOR and PVEC_SUBR, both b) and c) are always zero.
    	 Current layout limits the pseudovectors to 63 PVEC_xxx subtypes,
    	 4095 Lisp_Objects in GC-ed area and 4095 word-sized other slots.  */
    ptrdiff_t size;
    };
```

### Pseudovectors

``` c
/* In a pseudovector, the size field actually contains a word with one
   PSEUDOVECTOR_FLAG bit set, and one of the following values extracted
   with PVEC_TYPE_MASK to indicate the actual type.  */
enum pvec_type
{
  PVEC_NORMAL_VECTOR,
  PVEC_FREE,
  PVEC_PROCESS,
  PVEC_FRAME,
  PVEC_WINDOW,
  PVEC_BOOL_VECTOR,
  PVEC_BUFFER,
  PVEC_HASH_TABLE,
  PVEC_TERMINAL,
  PVEC_WINDOW_CONFIGURATION,
  PVEC_SUBR,
  PVEC_OTHER,            /* Should never be visible to Elisp code.  */
  PVEC_XWIDGET,
  PVEC_XWIDGET_VIEW,
  PVEC_THREAD,
  PVEC_MUTEX,
  PVEC_CONDVAR,
  PVEC_MODULE_FUNCTION,

  /* These should be last, check internal_equal to see why.  */
  PVEC_COMPILED,
  PVEC_CHAR_TABLE,
  PVEC_SUB_CHAR_TABLE,
  PVEC_RECORD,
  PVEC_FONT /* Should be last because it's used for range checking.  */
};
```

## Lisp Cons
## Lisp Float
# Lisp_Misc_Type
# Additional remacs types
