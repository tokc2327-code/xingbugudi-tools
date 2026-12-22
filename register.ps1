$ErrorActionPreference='Stop'
$exe=Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\pythonw.exe'
if (!(Test-Path $exe)) {throw $exe}
$dir=[Environment]::GetFolderPath('Programs')
$file=Join-Path $dir '云果烹饪助手.lnk'
$w=New-Object -ComObject WScript.Shell
$link=$w.CreateShortcut($file)
$link.TargetPath=$exe
$link.Arguments='-X utf8 "' + (Join-Path $PSScriptRoot 'panel.py') + '"'
$link.WorkingDirectory=$PSScriptRoot
$link.IconLocation=(Join-Path $PSScriptRoot 'teacup.ico')+',0'
$link.Save()
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CookingLink {
 [ComImport, Guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface Store {
  void Count(out uint n);
  void At(uint i,out Key k);
  void Get(ref Key k,out Value v);
  void Set(ref Key k,ref Value v);
  void Commit();
 }
 [StructLayout(LayoutKind.Sequential,Pack=4)] struct Key { public Guid id; public uint pid; }
 [StructLayout(LayoutKind.Explicit, Size=24)] struct Value {
  [FieldOffset(0)] public ushort vt;
  [FieldOffset(8)] public IntPtr str;
 }
 [DllImport("shell32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,PreserveSig=false)]
 static extern void SHGetPropertyStoreFromParsingName(string path,IntPtr ctx,uint flags,ref Guid iid,out Store store);
 public static void Register(string path,string id) {
  Guid iid=typeof(Store).GUID;
  Store store;
  SHGetPropertyStoreFromParsingName(path,IntPtr.Zero,2,ref iid,out store);
  Key key=new Key { id=new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"),pid=5 };
  Value val=new Value { vt=31,str=Marshal.StringToCoTaskMemUni(id) };
  try {store.Set(ref key,ref val);store.Commit();}
  finally { Marshal.FreeCoTaskMem(val.str);Marshal.ReleaseComObject(store); }
 }
}
"@
[CookingLink]::Register($file,'Xingbugudi.Yunguo.Cooking')
# SLDF_RUNAS_USER
$b=[IO.File]::ReadAllBytes($file)
$b[21]=$b[21] -bor 32
[IO.File]::WriteAllBytes($file,$b)
$item=(New-Object -ComObject Shell.Application).Namespace($dir).ParseName('云果烹饪助手.lnk')
$item.ExtendedProperty('System.AppUserModel.ID')
$w.CreateShortcut($file).IconLocation
$item.Verbs() | Select-Object -ExpandProperty Name
