mod policy;
use std::io;
fn main(){
    match policy::Policy::fit(io::stdin().lock()){
        Ok(p)=>print!("{}",p.serialize()),
        Err(e)=>{eprintln!("{e}");std::process::exit(1);}
    }
}
