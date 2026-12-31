#pragma once
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <cstdarg>
#include <cstdio>
#include <string>
namespace edup::vrinput {
class VrLog {
 std::wstring path_;
 ULONGLONG lastStatus_=0;
public:
 bool open(){
  wchar_t base[MAX_PATH]{};
  const DWORD n=GetEnvironmentVariableW(L"LOCALAPPDATA",base,MAX_PATH);
  if(!n||n>=MAX_PATH)return false;
  std::wstring dir=std::wstring(base)+L"\\EDUP-VR";
  CreateDirectoryW(dir.c_str(),nullptr);
  path_=dir+L"\\edup-vr-controllers.log";
  write("log opened");
  return true;
 }
 const std::wstring& path() const noexcept {return path_;}
 void write(const char* line){
  if(path_.empty()||!line)return;
  FILE* f=_wfopen(path_.c_str(),L"a");
  if(!f)return;
  SYSTEMTIME t{};GetLocalTime(&t);
  std::fprintf(f,"%04u-%02u-%02u %02u:%02u:%02u %s\n",t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,line);
  std::fclose(f);
 }
 void status(const char* line){
  const auto now=GetTickCount64();
  if(lastStatus_&&now-lastStatus_<1000)return;
  lastStatus_=now;write(line);
 }
};
}
#endif
