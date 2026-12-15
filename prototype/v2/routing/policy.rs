// Learned cost table. Stable scalar C ABI; Rust owns immutable policy state.
use std::io::{self, BufRead};
use std::collections::BTreeMap;
type Key = (u32,u32,u32);
#[derive(Default,Clone,Copy)]
struct Cell { n:u64, forward:u64, backward:u64 }
#[derive(Default)]
pub struct Policy { cells:BTreeMap<Key,Cell> }
fn bucket(n:u64)->u32 {
    if n==0 {0} else {(64-n.leading_zeros()).min(7)}
}
fn key(p:u32,f:u64,b:u64)->Key {(p,bucket(f),bucket(b))}
fn fields(line:&str)->Result<Vec<u64>,String> {
    line.split_whitespace().map(|x|x.parse::<u64>().map_err(|_|"invalid integer".to_string())).collect()
}
fn valid_property(p:u64)->bool {p==31 || p==279}
impl Policy {
    pub fn fit(reader:impl BufRead)->Result<Self,String> {
        let mut m=Self::default();
        for row in reader.lines() {
            let v=fields(&row.map_err(|e|e.to_string())?)?;
            if v.len()!=5 || !valid_property(v[0]) || v[3]==0 || v[4]==0 || v[3]>1_000_000 || v[4]>1_000_000 {return Err("invalid trace".into());}
            let c=m.cells.entry(key(v[0] as u32,v[1],v[2])).or_default();
            c.n=c.n.checked_add(1).ok_or("count overflow")?;
            c.forward=c.forward.checked_add(v[3]).ok_or("cost overflow")?;
            c.backward=c.backward.checked_add(v[4]).ok_or("cost overflow")?;
        }
        if m.cells.is_empty(){return Err("empty training".into())}
        Ok(m)
    }
    pub fn serialize(&self)->String {
        let mut out="II-ROUTE-1\n".to_string();
        for (&(p,f,b),c) in &self.cells {
            out.push_str(&format!("{p} {f} {b} {} {} {}\n",c.n,c.forward,c.backward));
        }
        out
    }
    pub fn parse(text:&str)->Result<Self,String>{
        let mut lines=text.lines();
        if lines.next()!=Some("II-ROUTE-1"){return Err("bad version".into())}
        let mut m=Self::default();
        for row in lines {
            let v=fields(row)?;
            if v.len()!=6 || !valid_property(v[0]) || v[1]>7 || v[2]>7 || v[3]==0 || v[3]>1_000_000 ||
                v[4]<v[3] || v[5]<v[3] || v[4]>v[3]*1_000_000 || v[5]>v[3]*1_000_000 {return Err("invalid cell".into())}
            if m.cells.insert((v[0] as u32,v[1] as u32,v[2] as u32),Cell{n:v[3],forward:v[4],backward:v[5]}).is_some(){return Err("duplicate cell".into())}
        }
        if m.cells.is_empty(){return Err("empty policy".into())}
        Ok(m)
    }
    pub fn choose(&self,p:u32,f:u64,b:u64)->u32{
        match self.cells.get(&key(p,f,b)) {
            Some(c) if c.n>=8 && c.backward!=c.forward => u32::from(c.backward<c.forward),
            _=>u32::from(b<f),
        }
    }
}
#[no_mangle]
pub unsafe extern "C" fn ii_policy_load(data:*const u8,len:usize)->*mut Policy {
    if data.is_null() || len==0 || len>65536{return std::ptr::null_mut()}
    // Caller owns readable buffer for exactly len bytes during this call.
    let bytes=unsafe{std::slice::from_raw_parts(data,len)};
    match std::str::from_utf8(bytes).map_err(|_|"utf8".to_string()).and_then(Policy::parse) {
        Ok(p)=>Box::into_raw(Box::new(p)),Err(_)=>std::ptr::null_mut()
    }
}
#[no_mangle]
pub unsafe extern "C" fn ii_policy_choose(p:*const Policy,property:u32,f:u64,b:u64)->u32{
    // Caller owns live immutable Policy handle until all calls finish.
    match unsafe{p.as_ref()} {Some(m)=>m.choose(property,f,b),None=>u32::from(b<f)}
}
#[no_mangle]
pub unsafe extern "C" fn ii_policy_free(p:*mut Policy){
    if !p.is_null(){drop(unsafe{Box::from_raw(p)})}
}
#[allow(dead_code)]
fn _io_marker(_:io::Error){}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn learns_and_roundtrips(){
        let data="31 4 2 10 100\n".repeat(8);
        let p=Policy::fit(data.as_bytes()).unwrap();
        assert_eq!(p.choose(31,4,2),0);
        assert_eq!(p.choose(279,4,2),1);
        assert_eq!(Policy::parse(&p.serialize()).unwrap().serialize(),p.serialize());
    }
    #[test]fn reject_bad(){
        for s in ["","II-ROUTE-2\n","II-ROUTE-1\n31 8 0 1 1 1\n","II-ROUTE-1\n31 1 2 1 0 1\n","II-ROUTE-1\n31 1 2 1 1 1\n31 1 2 1 1 1\n"]{
            assert!(Policy::parse(s).is_err());
        }
        assert!(Policy::fit("31 0 0 0 1\n".as_bytes()).is_err());
    }
}
