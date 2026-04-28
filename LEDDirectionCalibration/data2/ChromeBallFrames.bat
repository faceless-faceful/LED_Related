@echo off

set input=0428.mov

for %%t in (
00:00:19
00:00:23
00:00:28
00:00:36
00:00:41
00:00:47
00:00:52
00:00:57
00:01:05
00:01:11
00:01:15
00:01:19
00:01:25
00:01:29
00:01:34
00:01:39
00:01:44
00:01:50
00:01:56
00:02:01
00:02:07
00:02:15
00:02:19
00:02:26
00:02:31
00:02:36
00:02:40
00:02:45
00:02:49
00:02:54
) do (
    set "ts=%%t"
    setlocal enabledelayedexpansion

    rem 把冒号替换成下划线，用于文件名
    set "name=!ts::=_!"

    ffmpeg -i %input% -ss %%t -frames:v 1 output_!name!.png

    endlocal
)

pause


ffmpeg -i 0428.mov -ss 00:00:24 -frames:v 1 output_00_00_24.png